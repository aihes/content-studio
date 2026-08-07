#!/usr/bin/env python3
"""Install the stable robot presenter component and assets into a production."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parent.parent


def copy_missing(source: Path, target: Path) -> str:
    if target.exists() or target.is_symlink():
        return "skipped"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return "created"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Copy the stable RobotCirclePresenter into an existing Remotion production without overwriting files."
    )
    parser.add_argument("production", type=Path, help="Existing production directory")
    args = parser.parse_args()

    production = args.production.expanduser().resolve()
    if not production.is_dir():
        parser.error(f"production directory does not exist: {production}")

    files = {
        SKILL_DIR / "assets/remotion/RobotCirclePresenter.tsx": production
        / "src/components/RobotCirclePresenter.tsx",
        SKILL_DIR / "assets/robot-base-clean.png": production
        / "public/robot-presenter/robot-base-clean.png",
        SKILL_DIR / "assets/presenter-manifest.json": production
        / "public/robot-presenter/presenter-manifest.json",
        SKILL_DIR / "assets/mouth-shapes.json": production
        / "public/robot-presenter/mouth-shapes.json",
    }

    result = {"production": str(production), "created": [], "skipped": []}
    for source, target in files.items():
        status = copy_missing(source, target)
        result[status].append(str(target))

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
