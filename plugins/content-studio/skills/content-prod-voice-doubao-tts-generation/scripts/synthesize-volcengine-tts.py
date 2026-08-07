#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

from voice_mastering import MasteringError, master_audio


DEFAULT_ENV_FILE = Path.home() / ".config" / "content-studio" / "volcengine-tts.env"
V1_ENDPOINT = "https://openspeech.bytedance.com/api/v1/tts"
V3_SSE_ENDPOINT = "https://openspeech.bytedance.com/api/v3/tts/unidirectional/sse"


class TtsError(RuntimeError):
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


def read_text(args: argparse.Namespace) -> str:
    if args.text and args.text_file:
        raise TtsError("Use only one of --text or --text-file.")
    if args.text:
        return args.text.strip()
    if args.text_file:
        path = Path(args.text_file).expanduser()
        if not path.exists():
            raise TtsError(f"Text file does not exist: {path}")
        return path.read_text(encoding="utf-8").strip()
    raise TtsError("Provide --text or --text-file.")


def request_json_v1(payload: dict[str, Any], access_token: str, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(
        V1_ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer;{access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.read(800)
        raise TtsError(f"API error HTTP {exc.code}; provider body withheld") from exc
    except urllib.error.URLError as exc:
        raise TtsError(f"Network error: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise TtsError("API returned non-JSON response.") from exc


def ratio_to_rate(value: float) -> int:
    return max(-50, min(100, round((value - 1.0) * 100)))


def request_v3_sse(payload: dict[str, Any], headers: dict[str, str], timeout: float) -> tuple[bytes, dict[str, Any]]:
    req = urllib.request.Request(
        V3_SSE_ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    audio_parts: list[bytes] = []
    usage: dict[str, Any] = {}
    event_count = 0
    last_event: str | None = None
    logid: str | None = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            logid = resp.headers.get("X-Tt-Logid")
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                if line.startswith("event:"):
                    last_event = line.split(":", 1)[1].strip()
                    event_count += 1
                    continue
                if not line.startswith("data:"):
                    continue
                body = line.split(":", 1)[1].strip()
                try:
                    item = json.loads(body)
                except json.JSONDecodeError as exc:
                    raise TtsError(f"V3 SSE returned invalid JSON: {body[:300]}") from exc
                code = item.get("code")
                message = item.get("message")
                if code == 0 and item.get("data"):
                    try:
                        audio_parts.append(base64.b64decode(item["data"]))
                    except Exception as exc:
                        raise TtsError("V3 SSE returned undecodable audio data.") from exc
                elif code == 20000000:
                    if isinstance(item.get("usage"), dict):
                        usage = item["usage"]
                elif code not in (0, None):
                    raise TtsError(f"V3 SSE error event={last_event}: code={code}")
    except urllib.error.HTTPError as exc:
        exc.read(1200)
        raise TtsError(f"V3 SSE API error HTTP {exc.code}; provider body withheld") from exc
    except urllib.error.URLError as exc:
        raise TtsError(f"V3 SSE network error: {exc.reason}") from exc

    if not audio_parts:
        raise TtsError("V3 SSE completed without audio data.")
    return b"".join(audio_parts), {"usage": usage, "event_count": event_count, "logid": logid}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Synthesize speech with Volcengine/Doubao TTS.")
    parser.add_argument("--text")
    parser.add_argument("--text-file")
    parser.add_argument("--output", required=True)
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE))
    parser.add_argument("--api-version", choices=["v1-http", "v3-sse"], default=None)
    parser.add_argument("--resource-id", default=None)
    parser.add_argument("--voice", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--ignore-env-model", action="store_true", help="Do not inherit VOLC_TTS_MODEL from the env file.")
    parser.add_argument("--emotion", default=None)
    parser.add_argument("--ignore-env-emotion", action="store_true", help="Do not inherit VOLC_TTS_EMOTION from the env file.")
    parser.add_argument("--emotion-scale", type=int, default=None, help="Emotion intensity, usually 1-5 for supported Volcengine voices.")
    parser.add_argument("--context-text", action="append", default=None, help="Optional context_texts item for supported Doubao voice clone / emotional TTS models. May be repeated.")
    parser.add_argument("--context-placement", choices=["top-level", "additions", "both"], default="top-level", help="Where to place context_texts in V3 req_params for compatibility testing.")
    parser.add_argument("--model-type", type=int, default=None, help="Optional additions.model_type for V3 compatibility testing, e.g. 4 for clone 2.0 experiments.")
    parser.add_argument("--format", default="mp3", choices=["mp3", "wav", "pcm", "ogg_opus"])
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--bit-rate", type=int, default=128000)
    parser.add_argument("--speed", type=float, default=0.92)
    parser.add_argument("--volume", type=float, default=1.0)
    parser.add_argument("--pitch", type=float, default=1.0)
    parser.add_argument("--explicit-language", default="zh-cn")
    parser.add_argument("--timeout-seconds", type=float, default=120.0)
    parser.add_argument("--mastering-preset", choices=["none", "enhanced", "quiet-bed"], default="none", help="Post-process with preset ③ or ⑤; WAV output is recommended.")
    parser.add_argument("--bed", help="Music bed for --mastering-preset quiet-bed.")
    parser.add_argument("--mastering-lufs", type=float, default=-16.0)
    parser.add_argument("--mastering-true-peak", type=float, default=-1.5)
    parser.add_argument("--bed-gain-db", type=float, default=-24.0, help="Preset ⑤ music-bed level.")
    parser.add_argument("--raw-output", help="Optional path to retain the unmastered API response.")
    parser.add_argument("--dry-run", action="store_true", help="Validate parameters without calling the provider or writing audio.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    env_values = parse_env(Path(args.env_file).expanduser())
    api_version = args.api_version or os.environ.get("VOLC_TTS_API_VERSION") or env_values.get("VOLC_TTS_API_VERSION") or "v3-sse"
    appid = os.environ.get("VOLC_TTS_APPID") or env_values.get("VOLC_TTS_APPID")
    access_token = os.environ.get("VOLC_TTS_ACCESS_TOKEN") or env_values.get("VOLC_TTS_ACCESS_TOKEN")
    api_key = os.environ.get("VOLC_TTS_API_KEY") or env_values.get("VOLC_TTS_API_KEY")
    resource_id = args.resource_id or os.environ.get("VOLC_TTS_RESOURCE_ID") or env_values.get("VOLC_TTS_RESOURCE_ID") or "seed-tts-2.0"
    cluster = os.environ.get("VOLC_TTS_CLUSTER") or env_values.get("VOLC_TTS_CLUSTER") or "volcano_tts"
    voice = args.voice or os.environ.get("VOLC_TTS_VOICE") or os.environ.get("VOLC_TTS_SPEAKER") or env_values.get("VOLC_TTS_VOICE") or env_values.get("VOLC_TTS_SPEAKER")
    if not voice:
        voice = "zh_female_xiaohe_uranus_bigtts" if api_version == "v3-sse" else "BV700_streaming"
    model = args.model or (None if args.ignore_env_model else os.environ.get("VOLC_TTS_MODEL") or env_values.get("VOLC_TTS_MODEL"))
    if model is None and api_version == "v3-sse":
        model = "seed-tts-2.0-standard"
    emotion = args.emotion or (None if args.ignore_env_emotion else os.environ.get("VOLC_TTS_EMOTION") or env_values.get("VOLC_TTS_EMOTION"))

    text = read_text(args)
    if args.dry_run:
        print(json.dumps({
            "ok": True,
            "dry_run": True,
            "api_version": api_version,
            "resource_id": resource_id,
            "voice": voice,
            "model": model,
            "format": args.format,
            "sample_rate": args.sample_rate,
            "text_characters": len(text),
            "output": str(Path(args.output).expanduser()),
        }, ensure_ascii=False, indent=2))
        return 0

    if api_version == "v1-http" and (not appid or not access_token):
        print(json.dumps({"ok": False, "error": "Missing VOLC_TTS_APPID or VOLC_TTS_ACCESS_TOKEN"}, ensure_ascii=False), file=sys.stderr)
        return 2
    if api_version == "v3-sse" and not api_key and (not appid or not access_token):
        print(json.dumps({"ok": False, "error": "Missing VOLC_TTS_API_KEY, or VOLC_TTS_APPID + VOLC_TTS_ACCESS_TOKEN"}, ensure_ascii=False), file=sys.stderr)
        return 2

    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if args.mastering_preset == "quiet-bed" and not args.bed:
        print(json.dumps({"ok": False, "error": "--mastering-preset quiet-bed requires --bed"}, ensure_ascii=False), file=sys.stderr)
        return 2
    if args.mastering_preset != "quiet-bed" and args.bed:
        print(json.dumps({"ok": False, "error": "--bed is only valid with --mastering-preset quiet-bed"}, ensure_ascii=False), file=sys.stderr)
        return 2
    temporary_raw: Path | None = None
    synthesis_output = output
    if args.mastering_preset != "none":
        if args.raw_output:
            synthesis_output = Path(args.raw_output).expanduser().resolve()
            synthesis_output.parent.mkdir(parents=True, exist_ok=True)
        else:
            handle = tempfile.NamedTemporaryFile(
                prefix=f".{output.stem}-raw-", suffix=f".{args.format}", dir=output.parent, delete=False
            )
            handle.close()
            temporary_raw = Path(handle.name)
            synthesis_output = temporary_raw

    audio: dict[str, Any] = {
        "voice_type": voice,
        "encoding": args.format,
        "rate": args.sample_rate,
        "speed_ratio": args.speed,
        "volume_ratio": args.volume,
        "pitch_ratio": args.pitch,
        "explicit_language": args.explicit_language,
    }
    if emotion:
        audio["emotion"] = emotion
        audio["enable_emotion"] = True
    if args.emotion_scale is not None:
        audio["emotion_scale"] = args.emotion_scale

    start = time.perf_counter()
    metadata: dict[str, Any] = {}
    try:
        if api_version == "v1-http":
            payload = {
                "app": {
                    "appid": appid,
                    "token": access_token,
                    "cluster": cluster,
                },
                "user": {
                    "uid": "content-studio",
                },
                "audio": audio,
                "request": {
                    "reqid": str(uuid.uuid4()),
                    "text": text,
                    "text_type": "plain",
                    "operation": "query",
                    "silence_duration": "250",
                    "pure_english_opt": "1",
                },
            }
            data = request_json_v1(payload, access_token, args.timeout_seconds)
            if data.get("code") != 3000 or not data.get("data"):
                raise TtsError(f"API error code={data.get('code')}; provider body withheld")
            synthesis_output.write_bytes(base64.b64decode(data["data"]))
            metadata["reqid"] = data.get("reqid")
            addition = data.get("addition") if isinstance(data.get("addition"), dict) else {}
            metadata["duration_ms"] = addition.get("duration")
        else:
            audio_params: dict[str, Any] = {
                "format": args.format,
                "sample_rate": args.sample_rate,
                "bit_rate": args.bit_rate,
                "speech_rate": ratio_to_rate(args.speed),
                "loudness_rate": ratio_to_rate(args.volume),
            }
            if emotion:
                audio_params["emotion"] = emotion
            if args.emotion_scale is not None:
                audio_params["emotion_scale"] = args.emotion_scale
            additions: dict[str, Any] = {
                "silence_duration": 250,
                "enable_language_detector": True,
                "disable_markdown_filter": False,
            }
            if args.model_type is not None:
                additions["model_type"] = args.model_type
            if args.context_text and args.context_placement in ("additions", "both"):
                additions["context_texts"] = args.context_text

            req_params: dict[str, Any] = {
                "text": text,
                "speaker": voice,
                "audio_params": audio_params,
                "additions": json.dumps(additions, ensure_ascii=False),
            }
            if args.context_text and args.context_placement in ("top-level", "both"):
                req_params["context_texts"] = args.context_text
            if model:
                req_params["model"] = model
            payload = {
                "user": {
                    "uid": "content-studio",
                },
                "req_params": req_params,
            }
            headers = {
                "Content-Type": "application/json",
                "X-Api-Resource-Id": resource_id,
                "X-Api-Request-Id": str(uuid.uuid4()),
                "X-Control-Require-Usage-Tokens-Return": "text_words",
            }
            if api_key:
                headers["X-Api-Key"] = api_key
            else:
                headers["X-Api-App-Id"] = appid
                headers["X-Api-Access-Key"] = access_token
            audio_bytes, metadata = request_v3_sse(payload, headers, args.timeout_seconds)
            synthesis_output.write_bytes(audio_bytes)

        mastering: dict[str, Any] | None = None
        if args.mastering_preset != "none":
            mastering = master_audio(
                synthesis_output,
                output,
                preset=args.mastering_preset,
                bed=Path(args.bed) if args.bed else None,
                lufs=args.mastering_lufs,
                true_peak=args.mastering_true_peak,
                bed_gain_db=args.bed_gain_db,
            )
    except (TtsError, MasteringError) as exc:
        if temporary_raw is not None:
            temporary_raw.unlink(missing_ok=True)
        print(json.dumps({"ok": False, "error": str(exc), "api_version": api_version, "resource_id": resource_id, "voice": voice}, ensure_ascii=False), file=sys.stderr)
        return 1
    if temporary_raw is not None:
        temporary_raw.unlink(missing_ok=True)

    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    print(
        json.dumps(
            {
                "ok": True,
                "provider": "volcengine-doubao",
                "api_version": api_version,
                "path": str(output),
                "bytes": output.stat().st_size,
                "elapsed_ms": elapsed_ms,
                "resource_id": resource_id,
                "voice": voice,
                "model": model,
                "emotion": emotion,
                "model_type": args.model_type,
                "context_placement": args.context_placement,
                "format": args.format,
                "sample_rate": args.sample_rate,
                "duration_ms": metadata.get("duration_ms"),
                "usage": metadata.get("usage"),
                "event_count": metadata.get("event_count"),
                "logid": metadata.get("logid"),
                "reqid": metadata.get("reqid"),
                "mastering": mastering,
                "raw_path": str(synthesis_output) if args.raw_output else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
