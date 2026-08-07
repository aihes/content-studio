#!/usr/bin/env python3
"""Initialize a high-quality AI short-video production without overwriting work."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_ROOT = SKILL_ROOT / "assets" / "templates"

REQUIRED_DIRECTORIES = (
    "preproduction/keyframes",
    "audio",
    "subtitles/final",
    "public/evidence",
    "src",
    "out",
    "qa/encoded-frames",
    "review",
    "publish",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a gated AI short-video production directory."
    )
    parser.add_argument("output", type=Path, help="Production directory to create")
    parser.add_argument("--topic", default="待验证的 AI / Agent 主题")
    parser.add_argument("--audience", default="中文 AI 与 Agent 实践者")
    parser.add_argument("--platform", default="bilibili")
    parser.add_argument("--duration", type=int, default=60)
    parser.add_argument(
        "--style",
        choices=("whiteboard-evidence", "ui-evidence", "spatial-explainer"),
        default="whiteboard-evidence",
    )
    parser.add_argument(
        "--publish-mode",
        choices=("package-only", "explicit-upload"),
        default="package-only",
    )
    parser.add_argument(
        "--publish-requested",
        action="store_true",
        help="Set only when the user explicitly requested an upload.",
    )
    parser.add_argument(
        "--allow-existing",
        action="store_true",
        help="Create only missing files inside an existing directory.",
    )
    return parser.parse_args()


def render_template(text: str, context: dict[str, object]) -> str:
    rendered = text
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", str(value))
    return rendered


def initialize_production(
    output: Path,
    *,
    topic: str,
    audience: str,
    platform: str,
    duration: int,
    style: str,
    publish_mode: str,
    publish_requested: bool,
    allow_existing: bool = False,
) -> dict[str, list[str]]:
    if not 45 <= duration <= 90:
        raise ValueError("duration must be between 45 and 90 seconds")
    if not TEMPLATE_ROOT.is_dir():
        raise FileNotFoundError(f"template directory not found: {TEMPLATE_ROOT}")

    output = output.expanduser().resolve()
    if output.exists() and not output.is_dir():
        raise ValueError(f"output exists and is not a directory: {output}")
    if output.exists() and any(output.iterdir()) and not allow_existing:
        raise FileExistsError(
            f"output directory is not empty: {output}; use --allow-existing to add missing files"
        )

    output.mkdir(parents=True, exist_ok=True)
    for relative in REQUIRED_DIRECTORIES:
        (output / relative).mkdir(parents=True, exist_ok=True)

    now = datetime.now().astimezone().isoformat(timespec="seconds")
    effective_publish_mode = "explicit-upload" if publish_requested else publish_mode
    context: dict[str, object] = {
        "PRODUCTION_ID": output.name,
        "TOPIC": topic,
        "AUDIENCE": audience,
        "PLATFORM": platform,
        "DURATION": duration,
        "STYLE": style,
        "PUBLISH_MODE": effective_publish_mode,
        "PUBLISH_REQUESTED": json.dumps(publish_requested),
        "CREATED_AT": now,
    }

    created: list[str] = []
    skipped: list[str] = []
    for source in sorted(TEMPLATE_ROOT.rglob("*")):
        if not source.is_file():
            continue
        relative = source.relative_to(TEMPLATE_ROOT)
        destination = output / relative
        if destination.exists():
            skipped.append(relative.as_posix())
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text(encoding="utf-8")
        destination.write_text(render_template(text, context), encoding="utf-8")
        created.append(relative.as_posix())

    return {"created": created, "skipped": skipped}


def main() -> int:
    args = parse_args()
    try:
        result = initialize_production(
            args.output,
            topic=args.topic,
            audience=args.audience,
            platform=args.platform,
            duration=args.duration,
            style=args.style,
            publish_mode=args.publish_mode,
            publish_requested=args.publish_requested,
            allow_existing=args.allow_existing,
        )
    except (ValueError, FileNotFoundError, FileExistsError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"Initialized: {args.output.expanduser().resolve()}")
    print(f"Created: {len(result['created'])}")
    print(f"Skipped: {len(result['skipped'])}")
    for relative in result["created"]:
        print(f"  + {relative}")
    for relative in result["skipped"]:
        print(f"  = {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
