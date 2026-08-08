#!/usr/bin/env python3
"""Safely fill blank keys in one env file from existing env files."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


ASSIGNMENT = re.compile(r"^(?P<prefix>\s*(?:export\s+)?(?P<key>[A-Z][A-Z0-9_]*)\s*=)(?P<value>.*)$")
MAX_ENV_BYTES = 256 * 1024


def read_lines(path: Path) -> list[str]:
    if not path.is_file():
        raise ValueError(f"env file does not exist: {path}")
    if path.stat().st_size > MAX_ENV_BYTES:
        raise ValueError(f"env file exceeds {MAX_ENV_BYTES} bytes: {path}")
    return path.read_text(encoding="utf-8").splitlines()


def assignment_index(lines: list[str], path: Path) -> dict[str, tuple[int, str, str]]:
    found: dict[str, tuple[int, str, str]] = {}
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = ASSIGNMENT.fullmatch(line)
        if not match:
            raise ValueError(f"invalid env assignment at {path}:{index + 1}")
        key = match.group("key")
        if key in found:
            raise ValueError(f"duplicate env key {key} in {path}")
        found[key] = (index, match.group("prefix"), match.group("value").strip())
    return found


def is_blank(raw_value: str) -> bool:
    return raw_value.strip() in {"", "''", '\"\"'}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fill only blank, already-declared destination keys from one or more env files without printing values."
    )
    parser.add_argument("--destination", required=True)
    parser.add_argument("--source", action="append", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    destination = Path(args.destination).expanduser().resolve()
    destination_lines = read_lines(destination)
    destination_assignments = assignment_index(destination_lines, destination)

    source_values: dict[str, str] = {}
    source_count = 0
    for raw_source in args.source:
        source = Path(raw_source).expanduser().resolve()
        if not source.is_file():
            continue
        source_count += 1
        source_lines = read_lines(source)
        for key, (_, _, raw_value) in assignment_index(source_lines, source).items():
            if key in destination_assignments and not is_blank(raw_value) and key not in source_values:
                source_values[key] = raw_value

    updated_keys: list[str] = []
    preserved_keys: list[str] = []
    for key, (index, prefix, current_value) in destination_assignments.items():
        incoming = source_values.get(key)
        if incoming is None:
            continue
        if not is_blank(current_value):
            preserved_keys.append(key)
            continue
        destination_lines[index] = f"{prefix}{incoming}"
        updated_keys.append(key)

    if not args.dry_run and updated_keys:
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        temporary = destination.with_name(f".{destination.name}.tmp-{os.getpid()}")
        try:
            temporary.write_text("\n".join(destination_lines) + "\n", encoding="utf-8")
            temporary.chmod(0o600)
            os.replace(temporary, destination)
            destination.chmod(0o600)
        finally:
            if temporary.exists():
                temporary.unlink()

    print(
        json.dumps(
            {
                "ok": True,
                "dry_run": bool(args.dry_run),
                "sources_found": source_count,
                "updated_count": len(updated_keys),
                "updated_keys": sorted(updated_keys),
                "preserved_nonempty_count": len(preserved_keys),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
