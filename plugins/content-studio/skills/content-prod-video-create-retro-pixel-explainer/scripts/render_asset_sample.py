#!/usr/bin/env python3
"""Render and probe a short sample from staged Agent Workshop pixel assets."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


def run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    process = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise RuntimeError(
            f"command failed ({process.returncode}): {' '.join(command)}\n"
            f"stdout={process.stdout[-2000:]}\nstderr={process.stderr[-2000:]}"
        )
    return process


def contain(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    resampling = getattr(Image, "Resampling", Image).NEAREST
    copy = image.copy()
    copy.thumbnail(size, resampling)
    return copy


def paste_rgba(canvas: Image.Image, image: Image.Image, position: tuple[int, int]) -> None:
    rgba = image.convert("RGBA")
    canvas.alpha_composite(rgba, position)


def render_frame(library: Path, index: int, total: int) -> Image.Image:
    width, height = 640, 360
    canvas = Image.new("RGBA", (width, height), "#151b20")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 250, width, height), fill="#20282d")
    for x in range(0, width, 32):
        draw.line((x, 250, x + 52, 360), fill="#2d3940", width=1)
    draw.line((0, 250, width, 250), fill="#5bc7d8", width=2)

    runtime = contain(Image.open(library / "runtime-rows/container-module-states.png").convert("RGBA"), (210, 86))
    story = contain(Image.open(library / "story-rows/unfinished-bridge-states.png").convert("RGBA"), (205, 74))
    paste_rgba(canvas, runtime, (28, 157))
    paste_rgba(canvas, story, (410, 178))

    walk_index = (index // 3) % 8
    robot = contain(Image.open(library / f"robot-frames-v4-upright/walk-{walk_index}.png").convert("RGBA"), (112, 96))
    progress = index / max(1, total - 1)
    robot_x = int(60 + progress * 455)
    paste_rgba(canvas, robot, (robot_x, 180))

    draw.rounded_rectangle((22, 20, 618, 90), radius=8, fill="#202a30", outline="#4c6874", width=2)
    draw.text((40, 36), "AGENT WORKSHOP  /  RESEARCH -> CREATE -> VERIFY", fill="#e6eee9")
    draw.text((40, 61), f"FRAME {index + 1:02d}/{total:02d}   WALK {walk_index}   BUNDLED MIT ASSETS", fill="#67cfda")
    draw.rectangle((30, 318, 610, 334), fill="#12171a", outline="#52676f")
    draw.rectangle((31, 319, 31 + int(578 * progress), 333), fill="#d5a94e")
    return canvas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production", type=Path, help="An initialized retro pixel production directory.")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--frames", type=int, default=48)
    parser.add_argument("--fps", type=int, default=12)
    args = parser.parse_args()

    production = args.production.expanduser().resolve()
    library = production / "public/pixel-assets"
    output = args.output_dir.expanduser().resolve()
    required = [library / "manifest.json", library / "asset-manifest.json"]
    missing = [str(path) for path in required if not path.is_file()]
    tools = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe")}
    if missing or any(value is None for value in tools.values()):
        print(json.dumps({"ok": False, "missing_files": missing, "tools": tools}, ensure_ascii=False), file=sys.stderr)
        return 2

    output.mkdir(parents=True, exist_ok=True)
    video = output / "retro-pixel-starter.mp4"
    representative = output / "retro-pixel-starter-frame.png"
    with tempfile.TemporaryDirectory(prefix="content-studio-pixel-frames-") as temp_dir:
        frame_root = Path(temp_dir)
        for index in range(args.frames):
            frame = render_frame(library, index, args.frames)
            frame.save(frame_root / f"frame-{index:04d}.png")
            if index == args.frames // 2:
                frame.save(representative)
        run(
            [
                tools["ffmpeg"],
                "-y",
                "-framerate",
                str(args.fps),
                "-i",
                str(frame_root / "frame-%04d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(video),
            ],
            cwd=production,
        )

    probe_process = run(
        [tools["ffprobe"], "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        cwd=production,
    )
    probe = json.loads(probe_process.stdout)
    payload = {
        "ok": video.is_file() and representative.is_file(),
        "engine": "pillow-ffmpeg-smoke",
        "production": str(production),
        "asset_library": str(library),
        "video": str(video),
        "representative_frame": str(representative),
        "frames": args.frames,
        "fps": args.fps,
        "used_assets": [
            "robot-frames-v4-upright/walk-0.png..walk-7.png",
            "runtime-rows/container-module-states.png",
            "story-rows/unfinished-bridge-states.png",
        ],
        "streams": [
            {
                "codec_type": stream.get("codec_type"),
                "codec_name": stream.get("codec_name"),
                "width": stream.get("width"),
                "height": stream.get("height"),
            }
            for stream in probe.get("streams", [])
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
