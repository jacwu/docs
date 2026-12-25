"""LIMONAIA. Offline Blender scene and sound pipeline. See ../blender-python-courtyard-walk.md."""

from pathlib import Path
import argparse, os, shutil, subprocess, sys, hashlib

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"


def run(*args):
    subprocess.run([str(s) for s in args], cwd=ROOT, check=True)


def blender_path(override):
    name = override or os.environ.get("BLENDER") or shutil.which("blender")
    if not name and sys.platform == "darwin":
        name = "/Applications/Blender.app/Contents/MacOS/Blender"
    if not name or not (shutil.which(name) or Path(name).is_file()):
        raise SystemExit("未找到 Blender。用 --blender 指定 Blender 可执行文件的完整路径。")
    return Path(shutil.which(name) or name).resolve()


def check_files():
    hashes = ROOT / "SHA256SUMS.txt"
    count = 0
    if not hashes.is_file():
        raise SystemExit("找不到工程校验清单。")
    for entry in hashes.read_text(encoding="utf-8").splitlines():
        target, name = entry.split("  ", 1)
        path = ROOT / name
        if not path.is_file():
            raise SystemExit("缺少文件 " + name)
        sha = hashlib.sha256()
        with path.open("rb") as handle:
            for part in iter(lambda: handle.read(1024 * 1024), b""):
                sha.update(part)
        if target != sha.hexdigest():
            raise SystemExit("文件已变化 " + name)
        count += 1
    print("文件校验通过，共", count, "个文件。")


def main():
    p = argparse.ArgumentParser(description="柠檬庭院 · 离线渲染和校验")
    p.add_argument("action", choices=["frame", "movie", "rebuild", "verify", "mix", "checksum"])
    p.add_argument("--frame", type=int, default=958)
    p.add_argument("--preset", choices=["master", "study", "quick"], default="master")
    p.add_argument("--samples", type=int)
    p.add_argument("--scene", default="Limonaia_rebuilt_master.blend")
    p.add_argument(
        "--device",
        type=str.upper,
        choices=["AUTO", "METAL", "OPTIX", "CUDA", "HIP", "ONEAPI", "CPU"],
        default="AUTO",
    )
    p.add_argument("--blender")
    p.add_argument(
        "--no-water-check", action="store_true", help="场景或运镜已更改时可略过按原始坐标进行的水流检查"
    )
    p.add_argument(
        "--no-surface-check", action="store_true", help="场景包含有意设置的纯黑区域时，可略过异常表面检查"
    )
    p.add_argument("--fresh", action="store_true", help="重新渲染已缓存的帧")
    p.add_argument(
        "--share", action="store_true", help="用同一组调色帧生成适合转发的 8 Mbit/s 双遍编码文件"
    )
    args = p.parse_args()
    if args.action == "checksum":
        check_files()
        return
    if args.action == "mix":
        run(sys.executable, SRC / "remix.py")
        return
    if args.action == "rebuild":
        if not (ROOT / "sound" / "film.wav").exists():
            raise SystemExit("先执行 python render.py mix 生成音轨。")
        run(sys.executable, ROOT / "prepare_assets.py", "--check")
    blend = blender_path(args.blender)
    scene = (ROOT / args.scene).resolve()
    base = [blend, "--background", "--factory-startup", "--disable-autoexec"]
    flags = ["--python-exit-code", "1", "--python"]
    if args.action == "verify":
        run(*base, scene, *flags, SRC / "inspect_project.py")
        return
    if not 1 <= args.frame <= 1380:
        raise SystemExit("帧号范围是 1 到 1380。")
    presets = {
        "master": (1920, 1920, 48, 0.048, 4, 1),
        "study": (1280, 1280, 15, 0.079, 4, 1),
        "quick": (896, 1280, 5, 0.0, 3, 0),
    }
    w, outw, ns, threshold, depth, q = presets[args.preset]
    if args.samples is not None:
        if args.samples < 1:
            raise SystemExit("采样数应为正数。")
        ns = args.samples
    base_name = "Limonaia" if scene.name == "Limonaia_rebuilt_master.blend" else scene.stem
    label = "%s_%s_%03d" % (base_name, args.preset, ns)
    conf = [
        "--w",
        w,
        "--samples",
        ns,
        "--adaptive",
        threshold,
        "--bounces",
        depth,
        "--quality",
        q,
        "--blur",
        0.347,
        "--exr",
        "--device",
        args.device,
    ]
    if args.action == "rebuild":
        out = ROOT / ("Limonaia_rebuilt_" + args.preset + ".blend")
        run(*base, *flags, SRC / "run.py", "--", *conf, "--save", out)
        print(out)
        return
    if not scene.exists():
        raise SystemExit("Blender 工程不存在 " + str(scene))
    if not args.fresh:
        conf.append("--skip")
    # Use different frame caches for different scene edits.
    stamp = scene.stat().st_mtime_ns
    job = label + "_" + str(stamp)
    first = 1 if args.action == "movie" else args.frame
    last = 1380 if args.action == "movie" else first
    # Rebuild the Cycles device scene on each frame. Some Metal versions can
    # produce black shape-key surfaces when deforming meshes reuse old buffers.
    conf.append("--no-cache")
    sections = [
        (1, 207),
        (208, 365),
        (366, 399),
        (400, 481),
        (482, 620),
        (621, 764),
        (765, 898),
        (899, 1029),
        (1030, 1167),
        (1168, 1260),
        (1261, 1380),
    ]
    if args.action == "frame":
        sections = [(first, last)]
    raw = ROOT / "render" / job
    for a, b in sections:
        if not args.fresh and all(
            (raw / ("%04d.exr" % x)).exists() and (raw / ("%04d.exr" % x)).stat().st_size > 12000
            for x in range(a, b + 1)
        ):
            continue
        run(*base, scene, *flags, SRC / "batch.py", "--", *conf, "--label", job, "--range", f"{a}:{b}")
    sys.path.insert(0, str(SRC))
    from watercheck import inspect as check_jets, ranges
    from surfacecheck import inspect as check_surface

    def review(only=None):
        bad = set()
        if not args.no_surface_check:
            bad.update(check_surface(job, ROOT / "render", only=only))
        if not args.no_water_check:
            bad.update(check_jets(job, ROOT / "render", only=only))
        return sorted(bad)

    fixed = review([first] if args.action == "frame" else None)
    if fixed:
        print("复查受光表面和水流，刷新以下帧", ranges(fixed), flush=True)
        conf2 = [x for x in conf if x != "--skip"]
        run(
            *base, scene, *flags, SRC / "batch.py", "--", *conf2, "--label", job, "--range", ranges(fixed)
        )
        left = review(fixed)
        if left:
            print("仍有局部纯黑或暗色水流，建议目视确认", ranges(left), flush=True)
    output = job + ("_still" if args.action == "frame" else "_graded")
    finish = [
        sys.executable,
        SRC / "finish.py",
        job,
        output,
        "--start",
        first,
        "--last",
        last,
        "--w",
        outw,
    ]
    if args.action == "frame":
        finish += ["--window", 0]
    elif not args.fresh and not fixed:
        finish.append("--skip")
    run(*finish)
    if args.action == "frame":
        print(ROOT / "preview" / output / ("%04d.png" % args.frame))
    else:
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise SystemExit("请将 ffmpeg 和 ffprobe 加入 PATH，然后用原命令继续合成。")
        suffix = "_share.mp4" if args.share else ".mp4"
        mode = ["--share"] if args.share else ["--crf", 15]
        run(sys.executable, SRC / "encode.py", output, ROOT / (label + suffix), "--preset", "slow", *mode)


if __name__ == "__main__":
    main()
