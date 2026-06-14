#!/usr/bin/env python3
"""Mix individually generated dialogue lines into one AAC/M4A track."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
from pathlib import Path


def parse_clip(value: str) -> tuple[str, int, float, float]:
    parts = value.split(",")
    if len(parts) not in (3, 4):
        raise argparse.ArgumentTypeError("clip must be path,start_ms,volume[,tempo]")
    path = parts[0]
    start_ms = int(parts[1])
    volume = float(parts[2])
    tempo = float(parts[3]) if len(parts) == 4 else 1.0
    return path, start_ms, volume, tempo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clip", action="append", required=True, type=parse_clip, help="Audio clip as path,start_ms,volume[,tempo]")
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--ambient-volume", type=float, default=0.004)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    cmd = [args.ffmpeg, "-y", "-hide_banner"]
    for path, _, _, _ in args.clip:
        cmd += ["-i", path]

    filters = [f"anoisesrc=d={args.duration}:c=pink:r=44100:a={args.ambient_volume}[amb]"]
    mix_inputs = ["[amb]"]
    for index, (_, start_ms, volume, tempo) in enumerate(args.clip):
        label = f"a{index}"
        chain = f"[{index}:a]"
        if tempo != 1.0:
            chain += f"atempo={tempo},"
        chain += f"adelay={start_ms}:all=1,volume={volume}[{label}]"
        filters.append(chain)
        mix_inputs.append(f"[{label}]")

    filters.append(
        "".join(mix_inputs)
        + f"amix=inputs={len(mix_inputs)}:normalize=0,alimiter=limit=0.90,atrim=0:{args.duration},afade=t=out:st={max(args.duration - 0.28, 0):.2f}:d=0.28[a]"
    )
    filter_complex = ";".join(filters)

    cmd += [
        "-filter_complex",
        filter_complex,
        "-map",
        "[a]",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(output),
    ]

    subprocess.run(cmd, check=True)
    print(json.dumps({"ok": True, "output": str(output), "cmd": " ".join(shlex.quote(part) for part in cmd)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
