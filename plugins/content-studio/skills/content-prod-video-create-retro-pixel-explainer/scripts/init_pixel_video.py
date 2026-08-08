#!/usr/bin/env python3
"""Initialize missing Agent Workshop Pixel Style production files."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

from asset_pack import AssetPackError, load_manifest, stage, verify  # noqa: E402
from pixel_assets import BUNDLED_LIBRARY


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
    parser.add_argument("--assets", choices=["bundled", "none"], default="bundled")
    parser.add_argument("--asset-library", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    production = args.production.expanduser().resolve()
    width, height = ASPECTS[args.aspect]
    preproduction = production / "preproduction"
    component_source = Path(__file__).resolve().parents[1] / "assets" / "remotion" / "PixelSprite.tsx"
    pack_root = None
    pack = None
    checked = None
    catalog = {"assets": []}
    if args.assets == "bundled":
        configured = args.asset_library or (
            Path(os.environ["CONTENT_STUDIO_ASSET_LIBRARY"]).expanduser()
            if os.environ.get("CONTENT_STUDIO_ASSET_LIBRARY")
            else None
        )
        pack_root = (configured or BUNDLED_LIBRARY).resolve()
        try:
            pack = load_manifest(pack_root)
            checked = verify(pack_root, pack)
        except AssetPackError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1
        if not checked["ok"]:
            print(json.dumps(checked, ensure_ascii=False), file=sys.stderr)
            return 1
        catalog = json.loads((pack_root / "asset-manifest.json").read_text(encoding="utf-8"))
    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "production": str(production),
                    "assets": args.assets,
                    "asset_pack": checked,
                    "executed": False,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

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
        "canonical_manifest": "public/pixel-assets/asset-manifest.json" if pack is not None else None,
        "public_destination": "public/pixel-assets",
        "selected_assets": [asset["id"] for asset in catalog.get("assets", []) if asset.get("status") == "production"],
        "legacy_assets_require_explicit_review": False,
    }

    staged = None
    if pack_root is not None and pack is not None:
        try:
            staged = stage(pack_root, pack, production / "public" / "pixel-assets", dry_run=False)
        except AssetPackError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1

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
    print(
        json.dumps(
            {
                "ok": True,
                "production": str(production),
                "created": results,
                "assets": args.assets,
                "asset_pack": staged,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
