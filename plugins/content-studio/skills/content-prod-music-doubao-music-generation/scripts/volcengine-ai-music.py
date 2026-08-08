#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_ENV_FILE = Path.home() / ".config" / "content-studio" / "volcengine-ai-music.env"
DEFAULT_OUTPUT_DIR = Path(
    os.environ.get(
        "CONTENT_STUDIO_OUTPUT_DIR",
        Path.cwd() / "outputs" / "content-studio" / "content-prod-music-doubao-music-generation",
    )
)


class VolcMusicError(RuntimeError):
    pass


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


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hmac_sha256(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).digest()


def signing_key(secret_key: str, date: str, region: str, service: str) -> bytes:
    key_date = hmac_sha256(secret_key.encode("utf-8"), date)
    key_region = hmac_sha256(key_date, region)
    key_service = hmac_sha256(key_region, service)
    return hmac_sha256(key_service, "request")


def canonical_query(params: dict[str, str]) -> str:
    return urllib.parse.urlencode(sorted(params.items()), quote_via=urllib.parse.quote)


def signed_headers(
    *,
    method: str,
    host: str,
    path: str,
    query: dict[str, str],
    body: bytes,
    access_key: str,
    secret_key: str,
    region: str,
    service: str,
) -> dict[str, str]:
    now = dt.datetime.now(dt.timezone.utc)
    x_date = now.strftime("%Y%m%dT%H%M%SZ")
    short_date = x_date[:8]
    payload_hash = sha256_hex(body)
    headers = {
        "content-type": "application/json",
        "host": host,
        "x-content-sha256": payload_hash,
        "x-date": x_date,
    }
    signed_header_names = ";".join(sorted(headers))
    canonical_headers = "".join(f"{name}:{headers[name]}\n" for name in sorted(headers))
    canonical_request = "\n".join(
        [
            method.upper(),
            path,
            canonical_query(query),
            canonical_headers,
            signed_header_names,
            payload_hash,
        ]
    )
    credential_scope = f"{short_date}/{region}/{service}/request"
    string_to_sign = "\n".join(
        [
            "HMAC-SHA256",
            x_date,
            credential_scope,
            sha256_hex(canonical_request.encode("utf-8")),
        ]
    )
    signature = hmac.new(
        signing_key(secret_key, short_date, region, service),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    authorization = (
        "HMAC-SHA256 "
        f"Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_header_names}, "
        f"Signature={signature}"
    )
    return {
        "Content-Type": headers["content-type"],
        "Host": headers["host"],
        "X-Content-Sha256": headers["x-content-sha256"],
        "X-Date": headers["x-date"],
        "Authorization": authorization,
    }


class VolcMusicClient:
    def __init__(self, env_file: Path):
        values = parse_env(env_file)
        self.access_key = (
            os.environ.get("VOLCENGINE_AI_MUSIC_ACCESS_KEY_ID")
            or values.get("VOLCENGINE_AI_MUSIC_ACCESS_KEY_ID")
            or os.environ.get("VOLCENGINE_ACCESS_KEY_ID")
            or values.get("VOLCENGINE_ACCESS_KEY_ID")
        )
        self.secret_key = (
            os.environ.get("VOLCENGINE_AI_MUSIC_SECRET_ACCESS_KEY")
            or values.get("VOLCENGINE_AI_MUSIC_SECRET_ACCESS_KEY")
            or os.environ.get("VOLCENGINE_SECRET_ACCESS_KEY")
            or values.get("VOLCENGINE_SECRET_ACCESS_KEY")
        )
        self.host = os.environ.get("VOLCENGINE_AI_MUSIC_HOST") or values.get("VOLCENGINE_AI_MUSIC_HOST") or "open.volcengineapi.com"
        self.region = os.environ.get("VOLCENGINE_AI_MUSIC_REGION") or values.get("VOLCENGINE_AI_MUSIC_REGION") or "cn-beijing"
        self.service = os.environ.get("VOLCENGINE_AI_MUSIC_SERVICE") or values.get("VOLCENGINE_AI_MUSIC_SERVICE") or "imagination"
        self.version = os.environ.get("VOLCENGINE_AI_MUSIC_VERSION") or values.get("VOLCENGINE_AI_MUSIC_VERSION") or "2024-08-12"
        self.create_action_postpaid = (
            os.environ.get("VOLCENGINE_AI_MUSIC_CREATE_ACTION_POSTPAID")
            or values.get("VOLCENGINE_AI_MUSIC_CREATE_ACTION_POSTPAID")
            or "GenSongForTime"
        )
        self.create_action_prepaid = (
            os.environ.get("VOLCENGINE_AI_MUSIC_CREATE_ACTION_PREPAID")
            or values.get("VOLCENGINE_AI_MUSIC_CREATE_ACTION_PREPAID")
            or "GenSongV4"
        )
        self.create_bgm_action_postpaid = (
            os.environ.get("VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_POSTPAID")
            or values.get("VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_POSTPAID")
            or "GenBGMForTime"
        )
        self.create_bgm_action_prepaid = (
            os.environ.get("VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_PREPAID")
            or values.get("VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_PREPAID")
            or "GenBGM"
        )
        self.query_action = os.environ.get("VOLCENGINE_AI_MUSIC_QUERY_ACTION") or values.get("VOLCENGINE_AI_MUSIC_QUERY_ACTION") or "QuerySong"
        self.usage_action = os.environ.get("VOLCENGINE_AI_MUSIC_USAGE_ACTION") or values.get("VOLCENGINE_AI_MUSIC_USAGE_ACTION") or "QueryUsage"
        if not self.access_key or not self.secret_key:
            raise VolcMusicError(f"Missing access key or secret in env file: {env_file}")

    def request(
        self,
        *,
        action: str,
        method: str = "POST",
        payload: dict[str, Any] | None = None,
        timeout: float = 120.0,
    ) -> dict[str, Any]:
        query = {"Action": action, "Version": self.version}
        method = method.upper()
        body = b"" if payload is None else json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers = signed_headers(
            method=method,
            host=self.host,
            path="/",
            query=query,
            body=body,
            access_key=self.access_key,
            secret_key=self.secret_key,
            region=self.region,
            service=self.service,
        )
        url = f"https://{self.host}/?{canonical_query(query)}"
        req = urllib.request.Request(url, headers=headers, data=None if method == "GET" else body, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            exc.read(2000)
            raise VolcMusicError(f"HTTP {exc.code}; provider body withheld") from exc
        except urllib.error.URLError as exc:
            raise VolcMusicError(f"Network error: {exc.reason}") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise VolcMusicError("Provider returned a non-JSON response") from exc
        metadata = data.get("ResponseMetadata") or {}
        error = metadata.get("Error")
        if error:
            raise VolcMusicError(f"Provider error code={error.get('Code') or error.get('CodeN') or 'unknown'}")
        if data.get("Code") not in (0, None):
            raise VolcMusicError(f"Provider error code={data.get('Code')}")
        return data

    def query_usage(self) -> dict[str, Any]:
        return self.request(action=self.usage_action, method="GET", payload=None, timeout=60.0)

    def create_song(self, payload: dict[str, Any], *, billing: str) -> dict[str, Any]:
        action = self.create_action_prepaid if billing == "prepaid" else self.create_action_postpaid
        return self.request(action=action, method="POST", payload=payload, timeout=120.0)

    def create_bgm(self, payload: dict[str, Any], *, billing: str) -> dict[str, Any]:
        action = self.create_bgm_action_prepaid if billing == "prepaid" else self.create_bgm_action_postpaid
        return self.request(action=action, method="POST", payload=payload, timeout=120.0)

    def query_song(self, task_id: str) -> dict[str, Any]:
        return self.request(action=self.query_action, method="POST", payload={"TaskID": task_id}, timeout=60.0)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def download_audio(url: str, output: Path, timeout: float = 240.0) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            output.write_bytes(resp.read())
    except urllib.error.HTTPError as exc:
        exc.read(500)
        raise VolcMusicError(f"Audio download HTTP {exc.code}; provider body withheld") from exc
    except urllib.error.URLError as exc:
        raise VolcMusicError(f"Audio download network error: {exc.reason}") from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create/query Doubao Music songs via Volcengine AI Music.")
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--dry-run", action="store_true", help="Validate a request without credentials, network, or writes.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("usage", help="Validate credentials and query quota/usage.")

    create = subparsers.add_parser("create-song", help="Submit a song-generation task.")
    create.add_argument("--billing", choices=["postpaid", "prepaid"], default="postpaid")
    create.add_argument("--prompt", default="一首轻快温暖的中文流行短曲，适合产品功能介绍视频。")
    create.add_argument("--lyrics", default="")
    create.add_argument("--model-version", default="v4.3")
    create.add_argument("--genre", default="Pop")
    create.add_argument("--mood", default="Dynamic/Energetic")
    create.add_argument("--gender", choices=["Female", "Male"], default="Female")
    create.add_argument("--duration", type=int, default=30)
    create.add_argument("--lang", default="Chinese")
    create.add_argument("--format", choices=["mp3", "wav"], default="mp3")
    create.add_argument("--poll", action="store_true")
    create.add_argument("--poll-timeout", type=int, default=900)
    create.add_argument("--poll-interval", type=int, default=15)
    create.add_argument("--download", action="store_true")

    bgm = subparsers.add_parser("create-bgm", help="Submit a pure instrumental BGM-generation task.")
    bgm.add_argument("--billing", choices=["postpaid", "prepaid"], default="postpaid")
    bgm.add_argument("--text", required=True)
    bgm.add_argument("--version", default="v5.0")
    bgm.add_argument("--duration", type=int, default=30)
    bgm.add_argument("--enable-input-rewrite", action="store_true")
    bgm.add_argument("--poll", action="store_true")
    bgm.add_argument("--poll-timeout", type=int, default=900)
    bgm.add_argument("--poll-interval", type=int, default=15)
    bgm.add_argument("--download", action="store_true")

    query = subparsers.add_parser("query-song", help="Query a song-generation task.")
    query.add_argument("--task-id", required=True)
    query.add_argument("--download", action="store_true")

    return parser.parse_args()


def build_song_payload(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "Lyrics": args.lyrics,
        "Prompt": args.prompt,
        "ModelVersion": args.model_version,
        "Genre": args.genre,
        "Mood": args.mood,
        "Gender": args.gender,
        "Duration": args.duration,
        "Lang": args.lang,
        "VodFormat": args.format,
    }
    return {key: value for key, value in payload.items() if value not in ("", None)}


def build_bgm_payload(args: argparse.Namespace) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "Text": args.text,
        "Duration": args.duration,
        "EnableInputRewrite": args.enable_input_rewrite,
        "Version": args.version,
    }
    return {key: value for key, value in payload.items() if value not in ("", None)}


def poll_until_done(client: VolcMusicClient, task_id: str, timeout: int, interval: int) -> dict[str, Any]:
    deadline = time.time() + timeout
    last: dict[str, Any] | None = None
    while time.time() < deadline:
        last = client.query_song(task_id)
        result = last.get("Result") or {}
        status = result.get("Status")
        progress = result.get("Progress")
        print(json.dumps({"task_id": task_id, "status": status, "progress": progress}, ensure_ascii=False), flush=True)
        if status in (2, 3):
            return last
        time.sleep(interval)
    raise VolcMusicError(f"Timed out waiting for task {task_id}")


def result_audio_url(data: dict[str, Any]) -> str | None:
    result = data.get("Result") or {}
    detail = result.get("SongDetail") or {}
    return detail.get("AudioUrl")


def result_duration(data: dict[str, Any]) -> float | None:
    result = data.get("Result") or {}
    detail = result.get("SongDetail") or {}
    duration = detail.get("Duration")
    try:
        return None if duration is None else float(duration)
    except (TypeError, ValueError):
        return None


def main() -> int:
    args = parse_args()
    if args.dry_run:
        payload = build_song_payload(args) if args.command == "create-song" else build_bgm_payload(args) if args.command == "create-bgm" else {"task_id": getattr(args, "task_id", None)}
        print(json.dumps({"ok": True, "dry_run": True, "command": args.command, "payload": payload, "output_dir": str(Path(args.out_dir).expanduser())}, ensure_ascii=False, indent=2))
        return 0
    try:
        client = VolcMusicClient(Path(args.env_file).expanduser())
    except VolcMusicError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2
    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        if args.command == "usage":
            data = client.query_usage()
            write_json(out_dir / "usage.json", data)
            safe = {
                "ok": True,
                "result": data.get("Result"),
                "request_id": (data.get("ResponseMetadata") or {}).get("RequestId"),
                "saved": str(out_dir / "usage.json"),
            }
            print(json.dumps(safe, ensure_ascii=False, indent=2))
            return 0

        if args.command == "create-song":
            payload = build_song_payload(args)
            write_json(out_dir / "request-payload.json", payload)
            created = client.create_song(payload, billing=args.billing)
            write_json(out_dir / "create-response.json", created)
            task_id = ((created.get("Result") or {}).get("TaskID") or "").strip()
            if not task_id:
                raise VolcMusicError("Create response did not include TaskID")
            print(json.dumps({"ok": True, "task_id": task_id, "saved": str(out_dir / "create-response.json")}, ensure_ascii=False, indent=2))
            if args.poll or args.download:
                final = poll_until_done(client, task_id, args.poll_timeout, args.poll_interval)
                write_json(out_dir / "query-final.json", final)
                status = (final.get("Result") or {}).get("Status")
                if status != 2:
                    raise VolcMusicError(f"Task failed or did not succeed; status={status}")
                url = result_audio_url(final)
                if args.download:
                    if not url:
                        raise VolcMusicError("Task succeeded but no AudioUrl was returned.")
                    suffix = ".mp3" if args.format == "mp3" else ".wav"
                    audio_path = out_dir / f"doubao-music-test-{task_id}{suffix}"
                    download_audio(url, audio_path)
                    print(json.dumps({"downloaded": str(audio_path), "duration": result_duration(final)}, ensure_ascii=False, indent=2))
            return 0

        if args.command == "create-bgm":
            payload = build_bgm_payload(args)
            write_json(out_dir / "request-payload.json", payload)
            created = client.create_bgm(payload, billing=args.billing)
            write_json(out_dir / "create-response.json", created)
            task_id = ((created.get("Result") or {}).get("TaskID") or "").strip()
            if not task_id:
                raise VolcMusicError("Create response did not include TaskID")
            print(json.dumps({"ok": True, "task_id": task_id, "saved": str(out_dir / "create-response.json")}, ensure_ascii=False, indent=2))
            if args.poll or args.download:
                final = poll_until_done(client, task_id, args.poll_timeout, args.poll_interval)
                write_json(out_dir / "query-final.json", final)
                status = (final.get("Result") or {}).get("Status")
                if status != 2:
                    raise VolcMusicError(f"Task failed or did not succeed; status={status}")
                url = result_audio_url(final)
                if args.download:
                    if not url:
                        raise VolcMusicError("Task succeeded but no AudioUrl was returned.")
                    audio_path = out_dir / f"doubao-bgm-{task_id}.wav"
                    download_audio(url, audio_path)
                    print(json.dumps({"downloaded": str(audio_path), "duration": result_duration(final)}, ensure_ascii=False, indent=2))
            return 0

        if args.command == "query-song":
            data = client.query_song(args.task_id)
            write_json(out_dir / f"query-{args.task_id}.json", data)
            print(json.dumps({"ok": True, "status": (data.get("Result") or {}).get("Status"), "saved": str(out_dir / f"query-{args.task_id}.json")}, ensure_ascii=False, indent=2))
            if args.download:
                url = result_audio_url(data)
                if not url:
                    raise VolcMusicError("No AudioUrl in query response.")
                audio_path = out_dir / f"doubao-music-test-{args.task_id}.mp3"
                download_audio(url, audio_path)
                print(json.dumps({"downloaded": str(audio_path), "duration": result_duration(data)}, ensure_ascii=False, indent=2))
            return 0

        raise VolcMusicError(f"Unsupported command: {args.command}")
    except VolcMusicError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
