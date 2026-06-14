#!/usr/bin/env python3
"""Extend a video by cloning the final frame and replacing/attaching audio."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--duration", type=float, default=10.0)
    parser.add_argument("--source-duration", type=float, required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    extra = max(args.duration - args.source_duration, 0)
    cmd = [
        args.ffmpeg,
        "-y",
        "-hide_banner",
        "-i",
        args.video,
        "-i",
        args.audio,
        "-filter_complex",
        f"[0:v]tpad=stop_mode=clone:stop_duration={extra:.6f}[v]",
        "-map",
        "[v]",
        "-map",
        "1:a",
        "-t",
        f"{args.duration:.6f}",
        "-r",
        "24",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(output),
    ]
    subprocess.run(cmd, check=True)
    print(json.dumps({"ok": True, "output": str(output), "extra_seconds": extra}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
