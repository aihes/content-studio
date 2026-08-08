#!/usr/bin/env python3
"""Build or check the bundled Content Studio asset-pack manifests."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SKILLS = REPO / "plugins" / "content-studio" / "skills"


@dataclass(frozen=True)
class Group:
    pattern: str
    asset_type: str
    source: str
    source_url: str
    creator: str
    license: str


PACKS = {
    "gamified": {
        "root": SKILLS / "content-prod-video-create-gamified-tutorial" / "assets" / "starter-pack",
        "pack_id": "content-studio-gamified-starter-v1",
        "description": "CC0 starter assets for a deterministic game-like teaching video.",
        "license": "CC0-1.0",
        "redistribution_allowed": True,
        "groups": (
            Group("3d/animations/*.glb", "animation-library", "Universal Animation Library 2 Standard", "https://quaternius.com", "Quaternius", "CC0-1.0"),
            Group("3d/characters/*.glb", "character", "Universal Animation Library 2 Female Mannequin", "https://quaternius.com", "Quaternius", "CC0-1.0"),
            Group("3d/environment/*.glb", "environment", "Modular Space Kit", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("3d/environment/Textures/*.png", "environment-texture", "Modular Space Kit", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/health-bar.png", "hud", "UI Pack: Sci-Fi", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/quest-button.png", "hud", "UI Pack: Sci-Fi", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/crosshair.png", "hud", "UI Pack: Sci-Fi", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/hud-panel.png", "hud", "UI Pack: Sci-Fi", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/action-button.png", "hud", "UI Pack: Sci-Fi", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/reward-*.png", "reward-icon", "Game Icons", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("ui/quest-target.png", "quest-icon", "Game Icons", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("effects/explosion/*.png", "vfx-sequence", "Smoke Particle Pack", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("effects/flash/*.png", "vfx-sequence", "Smoke Particle Pack", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("effects/white-puff/*.png", "vfx-sequence", "Smoke Particle Pack", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("audio/*.ogg", "sound-effect", "Interface Sounds", "https://kenney.nl", "Kenney", "CC0-1.0"),
            Group("licenses/*.txt", "license", "Bundled upstream license text", "", "Upstream creators", "CC0-1.0"),
        ),
    },
    "pixel": {
        "root": SKILLS / "content-prod-video-create-retro-pixel-explainer" / "assets" / "agent-workshop",
        "pack_id": "content-studio-agent-workshop-pixel-v1",
        "description": "Production Agent Workshop robot frames and teaching props.",
        "license": "MIT",
        "redistribution_allowed": True,
        "groups": (
            Group("asset-manifest.json", "asset-catalog", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("robot-frames-v4-upright/*.png", "character-frame", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("terminal-frames-v4-stable/*.png", "character-frame", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("agent-robot-*.png", "character-preview", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("aseprite/*.json", "animation-metadata", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("runtime-rows/*.png", "runtime-prop", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
            Group("story-rows/*.png", "story-prop", "Agent Workshop Pixel", "", "Content Studio contributors", "MIT"),
        ),
    },
}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def build(pack: dict) -> dict:
    root: Path = pack["root"]
    entries: dict[str, dict] = {}
    for group in pack["groups"]:
        matches = sorted(path for path in root.glob(group.pattern) if path.is_file())
        if not matches:
            raise SystemExit(f"No files matched {root}:{group.pattern}")
        for path in matches:
            relative = path.relative_to(root).as_posix()
            if relative in entries:
                raise SystemExit(f"Asset matched multiple groups: {relative}")
            entries[relative] = {
                "path": relative,
                "type": group.asset_type,
                "source": group.source,
                "source_url": group.source_url,
                "creator": group.creator,
                "license": group.license,
                "redistribution_allowed": True,
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
    return {
        "schema_version": 1,
        "pack_id": pack["pack_id"],
        "description": pack["description"],
        "license": pack["license"],
        "redistribution_allowed": pack["redistribution_allowed"],
        "file_count": len(entries),
        "total_bytes": sum(entry["bytes"] for entry in entries.values()),
        "files": [entries[key] for key in sorted(entries)],
    }


def render(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()

    results = []
    ok = True
    for name, pack in PACKS.items():
        manifest = pack["root"] / "manifest.json"
        expected = render(build(pack))
        current = manifest.read_text(encoding="utf-8") if manifest.is_file() else None
        matches = current == expected
        if args.write and not matches:
            manifest.write_text(expected, encoding="utf-8")
            matches = True
        ok = ok and matches
        results.append({"pack": name, "manifest": str(manifest), "ok": matches})
    print(json.dumps({"ok": ok, "packs": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
