#!/usr/bin/env python3
"""Create a deterministic, workspace-local Content Studio render handoff."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_SKILLS = {
    "content-prod-video-add-robot-presenter-overlay",
    "content-prod-video-compose-remotion-video",
    "content-prod-video-create-gamified-tutorial",
    "content-prod-video-create-retro-pixel-explainer",
    "content-prod-video-create-shape-morph-effect",
    "content-prod-video-create-whiteboard-explainer",
}
PROJECT_RE = re.compile(r"^[a-z0-9][a-z0-9-]{2,63}$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_source(value: str, workspace: Path) -> Path:
    candidate = Path(value)
    if candidate.is_absolute() or ".." in candidate.parts or candidate.is_symlink():
        raise ValueError("source must be a non-symlink workspace-relative path")
    resolved = (workspace / candidate).resolve(strict=True)
    if workspace not in resolved.parents and resolved != workspace:
        raise ValueError("source escapes the workspace")
    for item in ([resolved] if resolved.is_file() else resolved.rglob("*")):
        if item.is_symlink():
            raise ValueError("source tree contains a symbolic link")
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", choices=sorted(ALLOWED_SKILLS), required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--prompt-file")
    parser.add_argument("--license-file", action="append", default=[])
    parser.add_argument("--render-command", required=True)
    args = parser.parse_args()
    try:
        if not PROJECT_RE.fullmatch(args.project_id):
            raise ValueError("project-id must be 3-64 lowercase letters, digits, or hyphens")
        workspace = Path.cwd().resolve()
        source = safe_source(args.source, workspace)
        package = workspace / "artifacts" / "content-studio" / args.project_id / "render-package"
        if package.exists():
            raise ValueError("render package already exists; choose a new project-id")
        (package / "sources").mkdir(parents=True)
        if source.is_dir():
            shutil.copytree(source, package / "sources" / source.name)
        else:
            shutil.copy2(source, package / "sources" / source.name)
        if args.prompt_file:
            prompt = safe_source(args.prompt_file, workspace)
            (package / "prompts").mkdir()
            shutil.copy2(prompt, package / "prompts" / prompt.name)
        if args.license_file:
            (package / "licenses").mkdir()
            for value in args.license_file:
                license_path = safe_source(value, workspace)
                shutil.copy2(license_path, package / "licenses" / license_path.name)
        files = []
        for path in sorted(package.rglob("*")):
            if path.is_file():
                files.append({"path": path.relative_to(package).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)})
        runtime_lock = {"content_studio_version": "0.3.1", "target": "macos", "skill": args.skill}
        (package / "runtime-lock.json").write_text(json.dumps(runtime_lock, indent=2) + "\n", encoding="utf-8")
        readme = f"# Render handoff\n\nSkill: `{args.skill}`\n\nRun on a trusted Mac with Content Studio 0.3.1:\n\n```bash\n{args.render_command}\n```\n\nVerify the final media with ffprobe, full decode, and representative frames.\n"
        (package / "README_RENDER.md").write_text(readme, encoding="utf-8")
        for path in (package / "runtime-lock.json", package / "README_RENDER.md"):
            files.append({"path": path.relative_to(package).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path)})
        manifest = {
            "schema_version": 1, "project_id": args.project_id, "skill": args.skill,
            "created_at": datetime.now(timezone.utc).isoformat(), "render_command": args.render_command,
            "files": sorted(files, key=lambda item: item["path"]),
        }
        (package / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "package": package.relative_to(workspace).as_posix(), "files": len(manifest["files"]), "manifest_sha256": sha256(package / "manifest.json")}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)[:400]}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
