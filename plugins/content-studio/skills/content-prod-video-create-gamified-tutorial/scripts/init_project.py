#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
BUNDLED_ASSETS = SKILL_ROOT / "assets" / "starter-pack"
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

from asset_pack import AssetPackError, load_manifest, stage, verify  # noqa: E402


def default_root() -> Path:
    configured = os.environ.get("CONTENT_STUDIO_OUTPUT_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.cwd() / "outputs" / "content-studio" / "content-prod-video-create-gamified-tutorial").resolve()


def slugify(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", value.strip()).strip("-").lower()
    return value or "tutorial"


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_json_if_missing(path: Path, data: dict) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, data)
    return True


def copy_tree_if_missing(source: Path, destination: Path) -> dict[str, int]:
    counts = {"copied": 0, "skipped": 0}
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        target = destination / path.relative_to(source)
        if target.exists():
            counts["skipped"] += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        counts["copied"] += 1
    return counts


def fail(message: str) -> int:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False), file=sys.stderr)
    return 1


def project_asset_manifest(pack: dict | None) -> dict:
    if pack is None:
        return {"version": 1, "pack_id": None, "assets": []}
    assets = []
    for entry in pack["files"]:
        assets.append(
            {
                "id": entry["path"].replace("/", ":"),
                "type": entry["type"],
                "source": entry["source"],
                "creator": entry["creator"],
                "license": entry["license"],
                "local_path": f"assets/gamified-starter/{entry['path']}",
                "usage": f"bundled {entry['type']}",
                "redistribution_allowed": entry["redistribution_allowed"],
                "bytes": entry["bytes"],
                "sha256": entry["sha256"],
            }
        )
    return {"version": 1, "pack_id": pack["pack_id"], "assets": assets}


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
    parser.add_argument("--assets", choices=["bundled", "none"], default="bundled")
    parser.add_argument(
        "--asset-library",
        type=Path,
        help="Manifest-backed pack root; overrides CONTENT_STUDIO_ASSET_LIBRARY and bundled assets.",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    project = args.output_root.expanduser() / (args.slug or slugify(args.topic))
    pack_root = None
    pack = None
    checked = None
    if args.assets == "bundled":
        configured = args.asset_library or (
            Path(os.environ["CONTENT_STUDIO_ASSET_LIBRARY"]).expanduser()
            if os.environ.get("CONTENT_STUDIO_ASSET_LIBRARY")
            else None
        )
        pack_root = (configured or BUNDLED_ASSETS).resolve()
        try:
            pack = load_manifest(pack_root)
            checked = verify(pack_root, pack)
        except AssetPackError as exc:
            return fail(str(exc))
        if not checked["ok"]:
            return fail("Asset pack verification failed: " + "; ".join(checked["errors"]))
    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "project_dir": str(project),
                    "approval_status": "pending",
                    "assets": args.assets,
                    "asset_pack": checked,
                    "executed": False,
                },
                ensure_ascii=False,
            )
        )
        return 0
    reused_project = project.exists() and any(project.iterdir())
    if reused_project and not (project / "preproduction/brief.json").is_file():
        return fail(f"Refusing to modify a non-Content-Studio project: {project}")

    (project / "preproduction/boards").mkdir(parents=True, exist_ok=True)
    (project / "qa/keyframes").mkdir(parents=True, exist_ok=True)
    template_result = copy_tree_if_missing(SKILL_ROOT / "assets/project-template", project)
    for folder in ("source/godot", "source/blender", "source/remotion"):
        (project / folder).mkdir(parents=True, exist_ok=True)

    staged = None
    if pack_root is not None and pack is not None:
        try:
            staged = stage(pack_root, pack, project / "assets/gamified-starter", dry_run=False)
        except AssetPackError as exc:
            return fail(str(exc))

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
    created = {
        "preproduction/brief.json": write_json_if_missing(project / "preproduction/brief.json", brief),
        "preproduction/concept-options.json": write_json_if_missing(
            project / "preproduction/concept-options.json", {"version": 1, "options": []}
        ),
    }
    asset_manifest = project_asset_manifest(pack)
    created["preproduction/asset-manifest.json"] = write_json_if_missing(
        project / "preproduction/asset-manifest.json", asset_manifest
    )
    if not reused_project:
        write_json(project / "asset-manifest.json", asset_manifest)
        created["asset-manifest.json"] = True
    else:
        created["asset-manifest.json"] = False
    text_files = {
        "preproduction/content-outline.md": f"# {args.topic}\n\n## Learning beats\n\n",
        "preproduction/voiceover-draft.txt": "",
    }
    for relative, content in text_files.items():
        target = project / relative
        if target.exists():
            created[relative] = False
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            created[relative] = True
    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project),
                "approval_status": "pending",
                "reused_project": reused_project,
                "created": created,
                "template": template_result,
                "assets": args.assets,
                "asset_pack": staged,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
