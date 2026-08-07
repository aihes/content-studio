#!/usr/bin/env python3
"""Initialize missing Agent Workshop Pixel Style production files."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


ASPECTS = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "4:3": (1440, 1080),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080),
}


def write_json_if_missing(path: Path, payload: dict) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def copy_if_missing(source: Path, destination: Path) -> bool:
    if destination.exists():
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("production", type=Path)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--audience", default="general audience")
    parser.add_argument("--learning-goal", required=True)
    parser.add_argument("--aspect", choices=sorted(ASPECTS), default="16:9")
    parser.add_argument("--language", default="zh")
    args = parser.parse_args()

    production = args.production.expanduser().resolve()
    width, height = ASPECTS[args.aspect]
    preproduction = production / "preproduction"
    component_source = Path(__file__).resolve().parents[1] / "assets" / "remotion" / "PixelSprite.tsx"

    plan = {
        "version": 1,
        "style": "agent-workshop-pixel",
        "topic": args.topic,
        "audience": args.audience,
        "learning_goal": args.learning_goal,
        "language": args.language,
        "aspect_ratio": args.aspect,
        "width": width,
        "height": height,
        "fps": 30,
        "engine": "remotion",
        "game_metaphor": "",
        "scenes": [],
    }
    selection = {
        "version": 1,
        "canonical_manifest": "2d-assets/retro-pixel/agent-workshop/asset-manifest.json",
        "public_destination": "public/pixel-assets",
        "selected_assets": [],
        "legacy_assets_require_explicit_review": True,
    }

    results = {
        str(preproduction / "pixel-style-plan.json"): write_json_if_missing(
            preproduction / "pixel-style-plan.json", plan
        ),
        str(preproduction / "asset-selection.json"): write_json_if_missing(
            preproduction / "asset-selection.json", selection
        ),
        str(production / "src" / "components" / "PixelSprite.tsx"): copy_if_missing(
            component_source, production / "src" / "components" / "PixelSprite.tsx"
        ),
    }
    print(json.dumps({"production": str(production), "created": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
