#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate three concept options and the production approval gate.")
    parser.add_argument("project_dir", type=Path)
    parser.add_argument("--require-approval", action="store_true")
    args = parser.parse_args()
    root = args.project_dir.expanduser().resolve()
    pre = root / "preproduction"
    errors = []

    required = ["brief.json", "content-outline.md", "voiceover-draft.txt", "concept-options.json", "asset-manifest.json"]
    for name in required:
        if not (pre / name).is_file():
            errors.append(f"missing preproduction/{name}")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, ensure_ascii=False, indent=2))
        return 1

    brief = load(pre / "brief.json")
    concepts = load(pre / "concept-options.json").get("options", [])
    assets = load(pre / "asset-manifest.json").get("assets", [])
    if len(concepts) != 3:
        errors.append(f"expected exactly 3 concept options, found {len(concepts)}")
    required_concept = {"id", "name", "thesis", "game_mechanic", "world", "characters", "enemies", "ui", "vfx", "audio", "complexity", "strengths", "weaknesses", "recommendation", "keyframes"}
    for index, concept in enumerate(concepts, 1):
        missing = sorted(required_concept - set(concept))
        if missing:
            errors.append(f"option {index} missing fields: {', '.join(missing)}")
        frames = concept.get("keyframes", [])
        if len(frames) < 3:
            errors.append(f"option {index} needs at least 3 keyframes")
        for frame in frames:
            if not (root / frame).is_file():
                errors.append(f"option {index} keyframe missing: {frame}")
    required_asset = {"id", "type", "source", "creator", "license", "local_path", "usage", "redistribution_allowed"}
    for asset in assets:
        missing = sorted(required_asset - set(asset))
        if missing:
            errors.append(f"asset {asset.get('id', '?')} missing fields: {', '.join(missing)}")
    if concepts and not assets:
        errors.append("asset manifest is empty")

    approval = root / "approval.json"
    if args.require_approval:
        if not approval.is_file():
            errors.append("approval.json is required before production")
        else:
            data = load(approval)
            if data.get("approval_status") != "approved":
                errors.append("approval_status must be approved")
            ids = {item.get("id") for item in concepts}
            if data.get("selected_concept_id") not in ids:
                errors.append("selected_concept_id does not match a concept option")
    elif brief.get("approval_status") != "pending":
        errors.append("preproduction brief must remain pending until explicit approval")

    result = {"ok": not errors, "approval_gate": "open" if args.require_approval and not errors else "closed", "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
