"""Rec.709 master and optional two-pass sharing copy from the same graded frames."""

from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
FPS = 30
FILTER = (
    "scale=in_range=full:out_range=tv:out_color_matrix=bt709:"
    "flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,"
    "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
)
PARAMS = (
    "keyint=60:min-keyint=30:scenecut=0:aq-mode=3:aq-strength=0.82:"
    "colorprim=bt709:transfer=bt709:colormatrix=bt709"
)


def call(command):
    subprocess.run([str(s) for s in command], check=True)


def verify(path, count):
    report = subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_streams", "-show_format", path]
    )
    video, audio = json.loads(report)["streams"]
    assert video["codec_name"] == "h264" and audio["codec_name"] == "aac"
    assert int(video["nb_frames"]) == count and video["avg_frame_rate"] == "30/1"
    assert abs(float(video["duration"]) - count / FPS) < 0.001
    assert abs(float(audio["duration"]) - count / FPS) < 0.003
    assert video["pix_fmt"] == "yuv420p" and video["color_range"] == "tv"
    for key in ["color_space", "color_primaries", "color_transfer"]:
        assert video[key] == "bt709", (key, video.get(key))
    assert int(audio["sample_rate"]) == 48000 and audio["channels"] == 2
    assert int(video["width"]) * 9 == int(video["height"]) * 16
    # Presentation timestamps must be consecutive even when B frames are present.
    packet_data = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_packets",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "json",
            path,
        ]
    )
    times = sorted(float(r["pts_time"]) for r in json.loads(packet_data)["packets"])
    assert len(times) == count and max(abs(t - i / FPS) for i, t in enumerate(times)) < 0.00001
    with path.open("rb") as handle:
        header = handle.read(8192)
        assert b"moov" in header and (
            b"mdat" not in header or header.index(b"moov") < header.index(b"mdat")
        )
    call(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "4",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ]
    )
    print(
        "Verified",
        video["width"],
        "x",
        video["height"],
        count,
        "frames, 30 fps,",
        video["duration"],
        "seconds,",
        audio["sample_rate"],
        "Hz stereo.",
        flush=True,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("name")
    p.add_argument("--crf", type=float, default=15.0)
    p.add_argument("--share", action="store_true", help="Two-pass H.264 at 8 Mbit/s, AAC at 256 kbit/s")
    p.add_argument("--preset", default="slow")
    p.add_argument("--threads", type=int, default=6)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--last", type=int, default=1380)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    assert 1 <= args.start <= args.last <= 1380
    count = args.last - args.start + 1
    destination = Path(args.name).resolve()
    if args.check:
        verify(destination, count)
        return
    work = ROOT / "preview" / args.label
    for i in range(args.start, args.last + 1):
        f = work / ("%04d.png" % i)
        if not f.is_file():
            raise FileNotFoundError(str(f))
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix=".limonaia-", dir=destination.parent) as tmp:
        part = Path(tmp) / "film.mp4"
        source = [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-loglevel",
            "warning",
            "-y",
            "-threads",
            min(4, args.threads),
            "-framerate",
            FPS,
            "-start_number",
            args.start,
            "-i",
            work / "%04d.png",
        ]
        video = [
            "-t",
            "%.9f" % (count / FPS),
            "-vf",
            FILTER,
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-preset",
            args.preset,
            "-threads:v",
            args.threads,
            "-x264-params",
            PARAMS,
            "-color_range",
            "tv",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
        ]
        if args.share:
            video += [
                "-b:v",
                "8000k",
                "-maxrate",
                "16M",
                "-bufsize",
                "24M",
                "-level:v",
                "4.1",
                "-refs",
                "4",
                "-passlogfile",
                Path(tmp) / "rate",
            ]
            print("Analysing shots for the 8 Mbit/s encode", flush=True)
            call(source + ["-map", "0:v:0", "-an"] + video + ["-pass", "1", "-f", "null", os.devnull])
            video += ["-pass", "2"]
        else:
            video += ["-crf", args.crf]
        call(
            source
            + [
                "-ss",
                "%.9f" % ((args.start - 1) / FPS),
                "-i",
                ROOT / "sound" / "film.wav",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
            ]
            + video
            + [
                "-movflags",
                "+faststart",
                "-video_track_timescale",
                "30000",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ac",
                "2",
                "-ar",
                "48000",
                "-metadata",
                "title=柠檬庭院  ·  Limonaia",
                "-metadata",
                "comment=Single take • Cycles • 30 fps",
                part,
            ]
        )
        verify(part, count)
        part.replace(destination)
    print(destination, round(destination.stat().st_size / 1048576, 2), "MiB")


if __name__ == "__main__":
    main()
