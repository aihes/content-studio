#!/usr/bin/env python3
"""Validate Agent Workshop sprite frames and Aseprite metadata."""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

from PIL import Image

SCRIPT_ROOT = Path(__file__).resolve().parent
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from pixel_assets import resolve_library


def alpha_bbox(path: Path) -> tuple[int, int, int, int] | None:
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A").point(lambda value: 255 if value > 8 else 0)
        return alpha.getbbox()


def validate(asset: dict, library: Path) -> list[str]:
    errors: list[str] = []
    animation = asset.get("animation")
    if not animation:
        return [f"{asset['id']}: asset has no animation metadata"]

    frame_paths = [Path(path) for path in sorted(glob.glob(str(library / animation["frames_glob"])))]
    expected_count = animation["frame_count"]
    expected_size = tuple(animation["canvas"])
    pivot = tuple(animation["pivot"])
    thresholds = animation["thresholds"]

    if len(frame_paths) != expected_count:
        errors.append(f"expected {expected_count} frames, found {len(frame_paths)}")
    if not frame_paths:
        return errors

    centers: list[float] = []
    heights: list[int] = []
    bottoms: list[int] = []
    for frame_path in frame_paths:
        with Image.open(frame_path) as image:
            if image.size != expected_size:
                errors.append(f"{frame_path.name}: size {image.size} != {expected_size}")
            if image.mode != "RGBA":
                errors.append(f"{frame_path.name}: mode {image.mode} is not RGBA")
            elif image.getchannel("A").getextrema()[0] == 255:
                errors.append(f"{frame_path.name}: image has no transparent pixels")
        bbox = alpha_bbox(frame_path)
        if bbox is None:
            errors.append(f"{frame_path.name}: empty visible frame")
            continue
        left, top, right, bottom = bbox
        centers.append((left + right) / 2)
        heights.append(bottom - top)
        bottoms.append(bottom)

    if centers and max(centers) - min(centers) > thresholds["max_center_drift"]:
        errors.append(f"visible center drift {max(centers) - min(centers):.1f}px exceeds threshold")
    if heights and max(heights) - min(heights) > thresholds["max_height_range"]:
        errors.append(f"visible height range {max(heights) - min(heights)}px exceeds threshold")
    if bottoms and max(bottoms) - min(bottoms) > thresholds["max_baseline_drift"]:
        errors.append(f"visible baseline drift {max(bottoms) - min(bottoms)}px exceeds threshold")
    if bottoms and abs(max(bottoms) - animation["baseline_y"]) > thresholds["max_baseline_offset"]:
        errors.append(f"visible baseline does not match declared y={animation['baseline_y']}")

    metadata_path = library / animation["aseprite_json"]
    if not metadata_path.is_file():
        errors.append(f"missing Aseprite JSON: {metadata_path}")
        return errors
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    tags = {tag["name"]: tag for tag in metadata.get("meta", {}).get("frameTags", [])}
    tag = tags.get(animation["tag"])
    if tag is None:
        errors.append(f"missing Aseprite tag {animation['tag']!r}")
    elif tag["to"] - tag["from"] + 1 != expected_count:
        errors.append(f"Aseprite tag {animation['tag']!r} has wrong frame count")

    durations = [frame.get("duration") for frame in metadata.get("frames", [])]
    expected_duration = round(1000 / animation["fps"])
    if len(durations) != expected_count or any(duration != expected_duration for duration in durations):
        errors.append(f"Aseprite durations must all be {expected_duration}ms")

    slices = metadata.get("meta", {}).get("slices", [])
    anchors = [item for item in slices if item.get("name") == "robot-anchor"]
    actual_pivot = None
    if anchors and anchors[0].get("keys"):
        actual_pivot = tuple(anchors[0]["keys"][0].get("pivot", {}).get(key) for key in ("x", "y"))
    if actual_pivot != pivot:
        errors.append(f"Aseprite pivot {actual_pivot} != declared {pivot}")
    if tuple(metadata.get("meta", {}).get("size", {}).get(key) for key in ("w", "h")) != (
        expected_size[0] * expected_count,
        expected_size[1],
    ):
        errors.append("Aseprite sheet size does not match horizontal frame layout")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--asset-library", type=Path)
    args = parser.parse_args()

    try:
        library = resolve_library(args.asset_library)
    except FileNotFoundError as exc:
        print(json.dumps({"valid": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    manifest_path = args.manifest.resolve() if args.manifest else library / "asset-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assets = {asset["id"]: asset for asset in manifest["assets"]}
    asset = assets.get(args.asset_id)
    if asset is None:
        print(f"Unknown asset ID: {args.asset_id}", file=sys.stderr)
        return 2
    errors = validate(asset, library)
    if errors:
        print(json.dumps({"asset_id": args.asset_id, "valid": False, "errors": errors}, indent=2))
        return 1
    print(json.dumps({"asset_id": args.asset_id, "valid": True}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
