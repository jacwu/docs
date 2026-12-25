"""Restore only the Poly Haven files listed in assets.json, with pinned SHA-256 digests."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "assets"


def matches(path, entry):
    if not path.is_file() or path.stat().st_size != entry["size"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"]


def restore(entry, local, proxy):
    rel = Path(entry["path"])
    uri = urlsplit(entry["url"])
    if (
        rel.is_absolute()
        or ".." in rel.parts
        or not rel.parts
        or rel.parts[0] == "limonaia"
        or not (TARGET / rel).resolve().is_relative_to(TARGET.resolve())
        or uri.scheme != "https"
        or uri.netloc != "dl.polyhaven.org"
    ):
        raise ValueError(f"Unexpected manifest entry: {rel}")
    dest = TARGET / rel
    if matches(dest, entry):
        return False
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"校验未通过，已保留原文件。移走后重试 {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        temp = Path(folder) / rel.name
        if local:
            shutil.copyfile(local / rel, temp)
        else:
            cmd = [
                "curl",
                "--disable",
                "--fail",
                "--location",
                "--silent",
                "--show-error",
                "--proto",
                "=https",
                "--connect-timeout",
                "10",
                "--max-time",
                "240",
                "--speed-limit",
                "8500",
                "--speed-time",
                "12",
                "--retry",
                "1",
                "--output",
                str(temp),
            ]
            if proxy:
                cmd.extend(["--proxy", proxy, "--noproxy", ""])
            subprocess.run([*cmd, entry["url"]], check=True)
        if not matches(temp, entry):
            raise ValueError(f"文件长度或 SHA-256 不匹配 {rel}")
        temp.rename(dest)
    return True


def main():
    parser = argparse.ArgumentParser(
        description="按项目清单恢复并校验 Poly Haven 文件，已有的合格文件会跳过。"
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--from-dir", type=Path, help="从已有离线工程的 assets 目录读取，不访问网络")
    source.add_argument("--proxy", help="仅用于这次下载的代理 URL")
    source.add_argument("--check", action="store_true", help="只校验本地文件")
    args = parser.parse_args()
    entries = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
    print(f"{len(entries)} files, {sum(e['size'] for e in entries) / 1e6:.2f} MB", flush=True)
    for i, entry in enumerate(entries, 1):
        if args.check:
            if not matches(TARGET / entry["path"], entry):
                raise SystemExit("缺失或校验失败 " + entry["path"])
        elif restore(entry, args.from_dir, args.proxy):
            print(f"{i}/{len(entries)} {entry['path']}", flush=True)
    print("Poly Haven 文件已全部校验。")


if __name__ == "__main__":
    main()
