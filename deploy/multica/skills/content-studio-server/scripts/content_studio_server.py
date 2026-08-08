#!/usr/bin/env python3
"""Stable JSON client for the KnowFlow Content Studio connector."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODES = {
    "content-asset-img-imagegen-style-library": "native",
    "content-asset-licensed-media-finder": "host-connector",
    "content-asset-video-video-highlight-skill": "host-connector",
    "content-asset-x-toolkit": "host-connector",
    "content-asset-youtube-toolkit": "host-connector",
    "content-idea-ai-news-radar": "native",
    "content-idea-china-social-radar": "host-connector",
    "content-idea-living-minds-council": "native",
    "content-prod-blog-content-creator": "native",
    "content-prod-img-html-css-social-card-renderer": "host-connector",
    "content-prod-img-imagegen-ian-xiaohei-illustrations": "native",
    "content-prod-model3d-seed3d-model-generation": "host-connector",
    "content-prod-music-doubao-music-generation": "host-connector",
    "content-prod-video-add-robot-presenter-overlay": "render-handoff",
    "content-prod-video-compose-remotion-video": "render-handoff",
    "content-prod-video-create-gamified-tutorial": "render-handoff",
    "content-prod-video-create-retro-pixel-explainer": "render-handoff",
    "content-prod-video-create-shape-morph-effect": "render-handoff",
    "content-prod-video-create-whiteboard-explainer": "render-handoff",
    "content-prod-video-generate-seedance-shot": "host-connector",
    "content-prod-voice-doubao-tts-generation": "host-connector",
}
SOCIAL_CONNECTORS = {
    "content-asset-x-toolkit": "knowflow-x-connector",
    "content-asset-youtube-toolkit": "knowflow-youtube-connector",
    "content-idea-china-social-radar": "knowflow-china-social-connector",
}


def emit(payload: dict, error: bool = False) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr if error else sys.stdout)
    return 1 if error else 0


def connector() -> tuple[str, str, str]:
    base = os.environ.get("KNOWFLOW_CONNECTOR_BASE_URL", "").rstrip("/")
    token = os.environ.get("KNOWFLOW_CONNECTOR_TOKEN", "")
    profile = os.environ.get("KNOWFLOW_CONNECTOR_PROFILE", "")
    if not base.startswith("http://127.0.0.1:") or len(token) < 24 or not profile:
        raise ValueError("Restricted KnowFlow connector environment is incomplete")
    return base, token, profile


def request(method: str, path: str, payload: dict | None = None) -> tuple[dict, bytes | None, dict]:
    base, token, profile = connector()
    body = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    req = urllib.request.Request(
        f"{base}/content-studio{path}",
        data=body,
        method=method,
        headers={
            "authorization": f"Bearer {token}",
            "x-knowflow-connector-profile": profile,
            "content-type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            content_type = response.headers.get("content-type", "")
            raw = response.read()
            if "application/json" in content_type:
                return json.loads(raw), None, dict(response.headers)
            return {}, raw, dict(response.headers)
    except urllib.error.HTTPError as exc:
        try:
            message = json.loads(exc.read()).get("error", "Connector request failed")
        except (json.JSONDecodeError, UnicodeDecodeError):
            message = "Connector request failed"
        raise ValueError(message) from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    route = sub.add_parser("route")
    route.add_argument("--skill", required=True)
    submit = sub.add_parser("submit")
    submit.add_argument("--action", required=True)
    submit.add_argument("--request-id", required=True)
    submit.add_argument("--input-json", default="{}")
    submit.add_argument("--allow-paid", action="store_true")
    status = sub.add_parser("status")
    status.add_argument("--job-id", required=True)
    download = sub.add_parser("download")
    download.add_argument("--job-id", required=True)
    download.add_argument("--file-id", required=True)
    download.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        if args.command == "route":
            mode = MODES.get(args.skill)
            if not mode:
                raise ValueError("Unknown Content Studio Skill")
            return emit({"ok": True, "skill": args.skill, "execution_mode": mode, "connector_skill": SOCIAL_CONNECTORS.get(args.skill)})
        if args.command == "submit":
            inputs = json.loads(args.input_json)
            if not isinstance(inputs, dict):
                raise ValueError("--input-json must be an object")
            result, _, _ = request("POST", "/jobs", {"action": args.action, "request_id": args.request_id, "allow_paid": args.allow_paid, "input": inputs})
            return emit(result)
        if args.command == "status":
            result, _, _ = request("GET", f"/jobs/{args.job_id}")
            return emit(result)
        output = Path(args.output)
        if output.is_absolute() or ".." in output.parts or output.is_symlink():
            raise ValueError("--output must be a non-symlink workspace-relative path")
        _, raw, _ = request("GET", f"/jobs/{args.job_id}/files/{args.file_id}")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(raw or b"")
        return emit({"ok": True, "output": output.as_posix(), "size": output.stat().st_size, "sha256": hashlib.sha256(output.read_bytes()).hexdigest()})
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        return emit({"ok": False, "error": str(exc)[:400]}, error=True)


if __name__ == "__main__":
    raise SystemExit(main())
