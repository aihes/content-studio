#!/usr/bin/env python3
"""List, verify, and stage a manifest-backed bundled asset pack."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any


class AssetPackError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def emit(payload: dict[str, Any], *, error: bool = False) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr if error else sys.stdout)
    return 1 if error else 0


def safe_asset_path(root: Path, relative: str) -> Path:
    if not relative or Path(relative).is_absolute():
        raise AssetPackError(f"Invalid asset path: {relative!r}")
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise AssetPackError(f"Asset path escapes pack root: {relative}") from exc
    return candidate


def load_manifest(root: Path) -> dict[str, Any]:
    path = root / "manifest.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AssetPackError(f"Cannot read bundled asset manifest: {path}") from exc
    required = {"schema_version", "pack_id", "license", "redistribution_allowed", "files"}
    missing = sorted(required - set(payload))
    if missing:
        raise AssetPackError(f"Manifest is missing fields: {', '.join(missing)}")
    if payload["schema_version"] != 1 or not isinstance(payload["files"], list):
        raise AssetPackError("Unsupported bundled asset manifest schema")
    return payload


def verify(root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    expected_paths: set[str] = set()
    total_bytes = 0
    for entry in manifest["files"]:
        relative = entry.get("path")
        if not isinstance(relative, str):
            errors.append("manifest entry has no string path")
            continue
        if relative in expected_paths:
            errors.append(f"duplicate manifest path: {relative}")
            continue
        expected_paths.add(relative)
        try:
            path = safe_asset_path(root, relative)
        except AssetPackError as exc:
            errors.append(str(exc))
            continue
        if not path.is_file():
            errors.append(f"missing: {relative}")
            continue
        actual_bytes = path.stat().st_size
        actual_sha = sha256(path)
        total_bytes += actual_bytes
        if actual_bytes != entry.get("bytes"):
            errors.append(f"size mismatch: {relative}")
        if actual_sha != entry.get("sha256"):
            errors.append(f"sha256 mismatch: {relative}")
        if not entry.get("license") or entry.get("redistribution_allowed") is not True:
            errors.append(f"license metadata incomplete: {relative}")

    actual_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    }
    for relative in sorted(actual_paths - expected_paths):
        errors.append(f"untracked file: {relative}")
    return {
        "ok": not errors,
        "pack_id": manifest["pack_id"],
        "license": manifest["license"],
        "redistribution_allowed": manifest["redistribution_allowed"],
        "file_count": len(expected_paths),
        "total_bytes": total_bytes,
        "errors": errors,
    }


def copy_verified(source: Path, destination: Path, expected_sha: str, *, dry_run: bool) -> str:
    if destination.is_file():
        if sha256(destination) == expected_sha:
            return "skipped"
        raise AssetPackError(f"Refusing to overwrite modified asset: {destination}")
    if destination.exists():
        raise AssetPackError(f"Asset destination is not a file: {destination}")
    if not dry_run:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    return "planned" if dry_run else "copied"


def stage(root: Path, manifest: dict[str, Any], destination: Path, *, dry_run: bool) -> dict[str, Any]:
    checked = verify(root, manifest)
    if not checked["ok"]:
        raise AssetPackError("Bundled asset verification failed before staging")
    destination = destination.expanduser().resolve()
    counts = {"copied": 0, "skipped": 0, "planned": 0}
    for entry in manifest["files"]:
        relative = entry["path"]
        result = copy_verified(root / relative, destination / relative, entry["sha256"], dry_run=dry_run)
        counts[result] += 1
    manifest_source = root / "manifest.json"
    result = copy_verified(
        manifest_source,
        destination / "manifest.json",
        sha256(manifest_source),
        dry_run=dry_run,
    )
    counts[result] += 1
    return {
        "ok": True,
        "pack_id": manifest["pack_id"],
        "destination": str(destination),
        "dry_run": dry_run,
        **counts,
        "total_bytes": checked["total_bytes"],
    }


def run_cli(pack_root: Path, argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="List the bundled asset catalog.")
    subparsers.add_parser("verify", help="Verify every bundled file and hash.")
    stage_parser = subparsers.add_parser("stage", help="Copy the verified pack into a project.")
    stage_parser.add_argument("--output-dir", required=True, type=Path)
    stage_parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        root = pack_root.resolve()
        manifest = load_manifest(root)
        if args.command == "list":
            checked = verify(root, manifest)
            return emit({**checked, "files": manifest["files"]}, error=not checked["ok"])
        if args.command == "verify":
            checked = verify(root, manifest)
            return emit(checked, error=not checked["ok"])
        return emit(stage(root, manifest, args.output_dir, dry_run=args.dry_run))
    except AssetPackError as exc:
        return emit({"ok": False, "error": str(exc)}, error=True)
