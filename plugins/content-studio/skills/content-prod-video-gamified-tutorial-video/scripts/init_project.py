#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]


def default_root() -> Path:
    configured = os.environ.get("CONTENT_STUDIO_OUTPUT_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.cwd() / "outputs" / "content-studio" / "content-prod-video-gamified-tutorial-video").resolve()


def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", value.strip()).strip("-").lower()
    return value or "tutorial"


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a gated gamified tutorial video project.")
    parser.add_argument("topic")
    parser.add_argument("--slug")
    parser.add_argument("--platform", required=True, help="youtube, bilibili, shorts, tiktok, etc.")
    parser.add_argument("--aspect", required=True, choices=["16:9", "9:16", "1:1", "4:3"])
    parser.add_argument("--duration", required=True, type=int, help="Target duration in seconds.")
    parser.add_argument("--language", required=True, choices=["zh", "en"])
    parser.add_argument("--audience", required=True)
    parser.add_argument("--learning-goal", required=True)
    parser.add_argument("--output-root", type=Path, default=default_root())
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    project = args.output_root.expanduser() / (args.slug or slugify(args.topic))
    if args.dry_run:
        print(json.dumps({"project_dir": str(project), "approval_status": "pending"}, ensure_ascii=False))
        return 0
    if project.exists() and any(project.iterdir()):
        raise SystemExit(f"Refusing to overwrite non-empty project: {project}")

    (project / "preproduction/boards").mkdir(parents=True, exist_ok=True)
    (project / "qa/keyframes").mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL_ROOT / "assets/project-template", project, dirs_exist_ok=True)
    for folder in ("source/godot", "source/blender", "source/remotion"):
        (project / folder).mkdir(parents=True, exist_ok=True)

    brief = {
        "version": 1,
        "topic": args.topic,
        "audience": args.audience,
        "learning_goal": args.learning_goal,
        "platform": args.platform,
        "aspect_ratio": args.aspect,
        "duration_seconds": args.duration,
        "language": args.language,
        "approval_status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    write_json(project / "preproduction/brief.json", brief)
    write_json(project / "preproduction/concept-options.json", {"version": 1, "options": []})
    write_json(project / "preproduction/asset-manifest.json", {"version": 1, "assets": []})
    (project / "preproduction/content-outline.md").write_text(f"# {args.topic}\n\n## Learning beats\n\n", encoding="utf-8")
    (project / "preproduction/voiceover-draft.txt").write_text("", encoding="utf-8")
    print(json.dumps({"project_dir": str(project), "approval_status": "pending"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
