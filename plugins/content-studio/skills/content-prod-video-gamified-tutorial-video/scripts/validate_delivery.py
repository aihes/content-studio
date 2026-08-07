#!/usr/bin/env python3
import argparse
import json
import shutil
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate final gamified tutorial video deliverables.")
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.project_dir.expanduser().resolve()
    required = ["approval.json", "final.mp4", "cover.png", "voiceover.txt", "scenes.json", "asset-manifest.json", "source-note.md", "qa/contact-sheet.png"]
    errors = [f"missing {name}" for name in required if not (root / name).is_file()]
    source_dirs = [root / "source/godot", root / "source/blender", root / "source/remotion"]
    if not any(path.is_dir() and any(path.iterdir()) for path in source_dirs):
        errors.append("at least one source engine directory must contain files")

    media = None
    if not args.dry_run and (root / "final.mp4").is_file():
        if not shutil.which("ffprobe"):
            errors.append("ffprobe is not installed")
        else:
            proc = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(root / "final.mp4")], capture_output=True, text=True)
            if proc.returncode:
                errors.append(f"ffprobe failed: {proc.stderr.strip()}")
            else:
                media = json.loads(proc.stdout)
                streams = media.get("streams", [])
                if not any(s.get("codec_type") == "video" for s in streams):
                    errors.append("final.mp4 has no video stream")
                if not any(s.get("codec_type") == "audio" for s in streams):
                    errors.append("final.mp4 has no audio stream")
    print(json.dumps({"ok": not errors, "errors": errors, "media": media}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
