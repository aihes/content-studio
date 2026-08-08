#!/usr/bin/env python3
"""Render and probe a short Godot sample from the bundled starter pack."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    process = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    if process.returncode != 0:
        raise RuntimeError(
            f"command failed ({process.returncode}): {' '.join(command)}\n"
            f"stdout={process.stdout[-2000:]}\nstderr={process.stderr[-2000:]}"
        )
    return process


def require_clean_godot_log(process: subprocess.CompletedProcess[str], label: str) -> None:
    combined = process.stdout + process.stderr
    markers = ("SCRIPT ERROR:", "ERROR:")
    if any(marker in combined for marker in markers):
        raise RuntimeError(f"Godot {label} reported an error:\n{combined[-4000:]}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="An initialized gamified project directory.")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--frames", type=int, default=90)
    args = parser.parse_args()

    project = args.project.expanduser().resolve()
    output = args.output_dir.expanduser().resolve()
    required = [project / "project.godot", project / "source/godot/Main.tscn", project / "assets/gamified-starter/manifest.json"]
    missing = [str(path) for path in required if not path.is_file()]
    tools = {name: shutil.which(name) for name in ("godot", "ffmpeg", "ffprobe")}
    if missing or any(value is None for value in tools.values()):
        print(json.dumps({"ok": False, "missing_files": missing, "tools": tools}, ensure_ascii=False), file=sys.stderr)
        return 2

    output.mkdir(parents=True, exist_ok=True)
    movie = output / "gamified-starter.avi"
    video = output / "gamified-starter.mp4"
    frame = output / "gamified-starter-frame.png"
    import_log = output / "godot-import.log"
    render_log = output / "godot-render.log"

    imported = run([tools["godot"], "--headless", "--path", str(project), "--import"], cwd=project)
    import_log.write_text(imported.stdout + imported.stderr, encoding="utf-8")
    require_clean_godot_log(imported, "import")
    rendered = run(
        [
            tools["godot"],
            "--path",
            str(project),
            "--write-movie",
            str(movie),
            "--fixed-fps",
            "30",
            "--quit-after",
            str(args.frames),
            "--resolution",
            "640x360",
            "--audio-driver",
            "Dummy",
            "--rendering-method",
            "gl_compatibility",
            "--disable-vsync",
        ],
        cwd=project,
    )
    render_log.write_text(rendered.stdout + rendered.stderr, encoding="utf-8")
    require_clean_godot_log(rendered, "render")
    run(
        [
            tools["ffmpeg"],
            "-y",
            "-i",
            str(movie),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            str(video),
        ],
        cwd=project,
    )
    run([tools["ffmpeg"], "-y", "-ss", "0.5", "-i", str(video), "-frames:v", "1", str(frame)], cwd=project)
    probe_process = run(
        [tools["ffprobe"], "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        cwd=project,
    )
    probe = json.loads(probe_process.stdout)
    streams = probe.get("streams", [])
    payload = {
        "ok": video.is_file() and frame.is_file(),
        "engine": "godot",
        "project": str(project),
        "video": str(video),
        "representative_frame": str(frame),
        "import_log": str(import_log),
        "render_log": str(render_log),
        "frames": args.frames,
        "streams": [
            {
                "codec_type": stream.get("codec_type"),
                "codec_name": stream.get("codec_name"),
                "width": stream.get("width"),
                "height": stream.get("height"),
                "sample_rate": stream.get("sample_rate"),
            }
            for stream in streams
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
