"""Export the timings stored by Cycles, without loading the image pixels."""

import argparse
import csv
from decimal import Decimal
from pathlib import Path
from statistics import median
import sys


def read_frames(folder):
    import OpenEXR

    for i in range(1, 1381):
        path = folder / f"{i:04d}.exr"
        header = OpenEXR.File(str(path), header_only=True).header()
        if int(header["Frame"]) != i:
            raise ValueError(f"Frame number mismatch in {path}")
        seconds = Decimal(0)
        for field in header["RenderTime"].split(":"):
            seconds = seconds * 60 + Decimal(field)
        yield i, f"{(i - 1) / 30:.3f}", f"{seconds:.2f}"


def main():
    cli = argparse.ArgumentParser(
        description="默认汇总文章中的 CSV。指定 --exr 时，从 EXR 头导出 CSV 到标准输出。"
    )
    cli.add_argument("--exr", type=Path, help="包含 0001.exr 到 1380.exr 的目录")
    args = cli.parse_args()
    if args.exr:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["frame", "timeline_seconds", "cycles_seconds"])
        writer.writerows(read_frames(args.exr))
        return

    path = Path(__file__).resolve().parent.parent / "render-times.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if [int(row["frame"]) for row in rows] != list(range(1, 1381)):
        raise ValueError("Expected 1,380 consecutive frames")
    times = [Decimal(row["cycles_seconds"]) for row in rows]
    for first, last in [(1, 248), (249, 620), (621, 957), (958, 1246), (1247, 1380), (1, 1380)]:
        part = times[first - 1 : last]
        print(
            f"{first:4}–{last:4}  {len(part):4} frames  {sum(part) / len(part):.2f} s/frame  {sum(part) / 60:.2f} min"
        )
    print(f"Total {sum(times):.2f} s, {sum(times) / 3600:.2f} h")
    print(
        f"Min {min(times)} s, median {median(times):.3f} s, max {max(times)} s at frame {times.index(max(times)) + 1}"
    )


if __name__ == "__main__":
    main()
