#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_ENV_FILE = Path.home() / ".config" / "content-studio" / "seedance.env"


class SeedanceError(RuntimeError):
    pass


def env_bool(value: str | None, default: bool = False) -> bool:
    if value is None or not value.strip():
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise SeedanceError("SEEDANCE_DEFAULT_WATERMARK must be true or false")


def parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("'\"")
    return values


def load_config(env_file: str | None) -> dict[str, str]:
    values = parse_env(Path(env_file).expanduser() if env_file else DEFAULT_ENV_FILE)
    for key in [
        "ARK_API_KEY",
        "VOLC_ARK_API_KEY",
        "ARK_CONTENT_GENERATION_ENDPOINT",
        "SEEDANCE_MODEL",
        "SEEDANCE_DEFAULT_RATIO",
        "SEEDANCE_DEFAULT_DURATION",
        "SEEDANCE_DEFAULT_WATERMARK",
    ]:
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def read_prompt(path: str) -> str:
    text = Path(path).expanduser().read_text(encoding="utf-8")
    match = re.search(r"## Prompt\s+(.+?)(?:\n## |\Z)", text, flags=re.S)
    if match:
        return match.group(1).strip()
    return text.strip()


def request_json(url: str, api_key: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.read(1200)
        raise SeedanceError(f"HTTP {exc.code}; provider body withheld") from exc
    except urllib.error.URLError as exc:
        raise SeedanceError(f"Network error: {exc.reason}") from exc


def get_json(url: str, api_key: str, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {api_key}"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.read(1200)
        raise SeedanceError(f"HTTP {exc.code}; provider body withheld") from exc
    except urllib.error.URLError as exc:
        raise SeedanceError(f"Network error: {exc.reason}") from exc


def task_id_from_response(data: dict[str, Any]) -> str:
    for path in [
        ("id",),
        ("task_id",),
        ("data", "id"),
        ("data", "task_id"),
    ]:
        cur: Any = data
        for key in path:
            if not isinstance(cur, dict) or key not in cur:
                cur = None
                break
            cur = cur[key]
        if isinstance(cur, str) and cur:
            return cur
    raise SeedanceError("Could not find a task id in the provider response")


def status_from_response(data: dict[str, Any]) -> str:
    for path in [
        ("status",),
        ("data", "status"),
        ("task_status",),
        ("data", "task_status"),
    ]:
        cur: Any = data
        for key in path:
            if not isinstance(cur, dict) or key not in cur:
                cur = None
                break
            cur = cur[key]
        if isinstance(cur, str) and cur:
            return cur.lower()
    return ""


def find_video_url(data: Any) -> str | None:
    if isinstance(data, dict):
        for key in ["url", "video_url", "content_url", "download_url"]:
            value = data.get(key)
            if isinstance(value, str) and value.startswith("http") and any(x in value.lower() for x in [".mp4", "video", "tos"]):
                return value
        for value in data.values():
            found = find_video_url(value)
            if found:
                return found
    elif isinstance(data, list):
        for value in data:
            found = find_video_url(value)
            if found:
                return found
    return None


def download(url: str, output: Path, timeout: float) -> None:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            output.write_bytes(resp.read())
    except urllib.error.URLError as exc:
        raise SeedanceError(f"Download failed: {exc.reason}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create and optionally poll a Seedance Ark content-generation task.")
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--first-frame-url", help="Public image URL to use as the first video frame.")
    parser.add_argument("--last-frame-url", help="Public image URL to use as the last video frame.")
    parser.add_argument("--env-file")
    parser.add_argument("--ratio", default=None)
    parser.add_argument("--duration", type=int, default=None)
    parser.add_argument("--resolution", default="720p")
    parser.add_argument("--video-name", default="seedance-video-raw.mp4")
    parser.add_argument("--watermark", action="store_true")
    parser.add_argument("--generate-audio", action="store_true")
    parser.add_argument("--poll", action="store_true")
    parser.add_argument("--poll-interval", type=float, default=10.0)
    parser.add_argument("--max-wait", type=float, default=900.0)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--dry-run", action="store_true", help="Validate the request without credentials, network, or writes.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = load_config(args.env_file)
    api_key = config.get("ARK_API_KEY") or config.get("VOLC_ARK_API_KEY")
    endpoint = config.get("ARK_CONTENT_GENERATION_ENDPOINT")
    model = config.get("SEEDANCE_MODEL", "doubao-seedance-2-0-260128")
    out_dir = Path(args.output_dir).expanduser().resolve()
    prompt = read_prompt(args.prompt_file)
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    if args.first_frame_url:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": args.first_frame_url},
                "role": "first_frame",
            }
        )
    if args.last_frame_url:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": args.last_frame_url},
                "role": "last_frame",
            }
        )
    payload: dict[str, Any] = {
        "model": model,
        "content": content,
        "generate_audio": bool(args.generate_audio),
        "ratio": args.ratio or config.get("SEEDANCE_DEFAULT_RATIO", "9:16"),
        "duration": args.duration or int(config.get("SEEDANCE_DEFAULT_DURATION", "8")),
        "watermark": bool(args.watermark) or env_bool(config.get("SEEDANCE_DEFAULT_WATERMARK")),
    }
    if args.resolution:
        payload["resolution"] = args.resolution

    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "payload": payload, "output_dir": str(out_dir)}, ensure_ascii=False, indent=2))
        return 0
    if not api_key or not endpoint:
        print(json.dumps({"ok": False, "error": "Missing Ark config"}, ensure_ascii=False), file=sys.stderr)
        return 2

    raw_dir = out_dir / "raw"
    log_dir = out_dir / "logs"
    raw_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    (log_dir / "request.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        create_response = request_json(endpoint, api_key, payload, args.timeout)
        (log_dir / "create-response.json").write_text(json.dumps(create_response, ensure_ascii=False, indent=2), encoding="utf-8")
        task_id = task_id_from_response(create_response)
        result = {"ok": True, "task_id": task_id, "create_response": str(log_dir / "create-response.json")}

        if args.poll:
            task_url = endpoint.rstrip("/") + "/" + task_id
            start = time.monotonic()
            last_response: dict[str, Any] = {}
            while True:
                last_response = get_json(task_url, api_key, args.timeout)
                (log_dir / "latest-task-response.json").write_text(json.dumps(last_response, ensure_ascii=False, indent=2), encoding="utf-8")
                status = status_from_response(last_response)
                if status in {"succeeded", "success", "completed", "done"}:
                    break
                if status in {"failed", "error", "cancelled", "canceled"}:
                    raise SeedanceError(f"Task failed with status={status}")
                if time.monotonic() - start > args.max_wait:
                    raise SeedanceError(f"Timed out waiting for task {task_id}; last status={status!r}")
                print(json.dumps({"task_id": task_id, "status": status or "unknown", "waited_seconds": round(time.monotonic() - start, 1)}, ensure_ascii=False), flush=True)
                time.sleep(args.poll_interval)

            video_url = find_video_url(last_response)
            if not video_url:
                raise SeedanceError("Task succeeded but the provider response contained no downloadable video URL")
            video_path = raw_dir / args.video_name
            download(video_url, video_path, args.timeout)
            result.update({"status": "succeeded", "video": str(video_path), "video_bytes": video_path.stat().st_size})

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except SeedanceError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
