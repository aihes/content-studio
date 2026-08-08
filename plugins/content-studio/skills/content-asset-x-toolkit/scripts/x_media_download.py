#!/usr/bin/env python3
"""Inspect or download authorized public X media through yt-dlp."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse


SKILL_NAME = "content-asset-x-toolkit"


class ToolkitError(RuntimeError):
    """An expected, privacy-safe command failure."""


def emit(payload: dict[str, object], *, error: bool = False) -> int:
    stream = sys.stderr if error else sys.stdout
    print(json.dumps(payload, ensure_ascii=False), file=stream)
    return 1 if error else 0


def require_x_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or parsed.netloc.lower() not in {
        "x.com",
        "www.x.com",
        "twitter.com",
        "www.twitter.com",
    }:
        raise ToolkitError("URL must be a public x.com or twitter.com URL")
    return value


def output_dir(args: argparse.Namespace) -> Path:
    if args.output_dir:
        return args.output_dir.expanduser().resolve()
    configured = os.environ.get("CONTENT_STUDIO_OUTPUT_DIR")
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.cwd() / "outputs" / "content-studio" / SKILL_NAME).resolve()


def base_command(args: argparse.Namespace) -> list[str]:
    executable = shutil.which("yt-dlp")
    if not executable:
        raise ToolkitError("yt-dlp is not available on PATH; run content-studio doctor --json")
    command = [
        executable,
        "--no-update",
        "--no-progress",
        "--no-warnings",
        "--socket-timeout",
        str(args.timeout),
        "--retries",
        "0",
        "--extractor-retries",
        "0",
    ]
    if args.cookies_from_browser:
        command.extend(["--cookies-from-browser", args.cookies_from_browser])
    if args.proxy:
        command.extend(["--proxy", args.proxy])
    return command


def safe_metadata(payload: dict[str, object], *, include_formats: bool) -> dict[str, object]:
    safe: dict[str, object] = {
        "id": payload.get("id"),
        "title": payload.get("title"),
        "webpage_url": payload.get("webpage_url") or payload.get("original_url"),
        "duration": payload.get("duration"),
        "live_status": payload.get("live_status"),
        "ext": payload.get("ext"),
    }
    if include_formats:
        formats = payload.get("formats")
        if isinstance(formats, list):
            safe["formats"] = [
                {
                    "format_id": item.get("format_id"),
                    "ext": item.get("ext"),
                    "height": item.get("height"),
                    "vcodec": item.get("vcodec"),
                    "acodec": item.get("acodec"),
                }
                for item in formats[:100]
                if isinstance(item, dict)
            ]
    return safe


def run_metadata(args: argparse.Namespace) -> dict[str, object]:
    command = [*base_command(args), "--dump-single-json", "--skip-download", args.url]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False, timeout=args.timeout + 10)
    except subprocess.TimeoutExpired as exc:
        raise ToolkitError("yt-dlp metadata lookup timed out") from exc
    if proc.returncode != 0:
        raise ToolkitError(f"yt-dlp metadata lookup failed with exit code {proc.returncode}")
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ToolkitError("yt-dlp returned invalid metadata JSON") from exc
    if not isinstance(payload, dict):
        raise ToolkitError("yt-dlp returned an unexpected metadata shape")
    return safe_metadata(payload, include_formats=args.list_formats)


def run_download(args: argparse.Namespace) -> Path:
    destination = output_dir(args)
    destination.mkdir(parents=True, exist_ok=True)
    command = [
        *base_command(args),
        "--print",
        "after_move:filepath",
        "--output",
        str(destination / "%(title).120B-%(id)s.%(ext)s"),
    ]
    audio_only = args.kind == "space" or "/i/spaces/" in args.url
    if audio_only:
        command.extend(["--extract-audio", "--audio-format", "m4a"])
    if args.format:
        command.extend(["--format", args.format])
    command.append(args.url)
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False, timeout=args.timeout + 60)
    except subprocess.TimeoutExpired as exc:
        raise ToolkitError("yt-dlp download timed out") from exc
    if proc.returncode != 0:
        raise ToolkitError(f"yt-dlp download failed with exit code {proc.returncode}")
    candidates = [Path(line.strip()).expanduser() for line in proc.stdout.splitlines() if line.strip()]
    if not candidates:
        raise ToolkitError("yt-dlp did not report an output file")
    result = candidates[-1].resolve()
    if not result.is_file():
        raise ToolkitError("yt-dlp reported an output file that does not exist")
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--kind", choices=("auto", "video", "space"), default="auto")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--metadata-only", action="store_true")
    parser.add_argument("--list-formats", action="store_true")
    parser.add_argument("--format")
    parser.add_argument("--cookies-from-browser")
    parser.add_argument("--proxy")
    parser.add_argument("--timeout", type=int, default=30, choices=range(5, 301), metavar="SECONDS")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        args.url = require_x_url(args.url)
        if args.dry_run:
            return emit(
                {
                    "ok": True,
                    "dry_run": True,
                    "kind": args.kind,
                    "metadata_only": args.metadata_only or args.list_formats,
                    "output_dir": str(output_dir(args)),
                    "uses_browser_session": bool(args.cookies_from_browser),
                    "uses_proxy": bool(args.proxy),
                }
            )
        if args.metadata_only or args.list_formats:
            return emit({"ok": True, "metadata": run_metadata(args)})
        result = run_download(args)
        return emit({"ok": True, "output": str(result), "kind": args.kind})
    except ToolkitError as exc:
        return emit({"ok": False, "error": str(exc)}, error=True)


if __name__ == "__main__":
    raise SystemExit(main())
