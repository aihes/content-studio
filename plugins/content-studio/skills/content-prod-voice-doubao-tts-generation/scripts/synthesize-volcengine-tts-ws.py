#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import os
import struct
import sys
import tempfile
import uuid
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path

from voice_mastering import MasteringError, master_audio


URL = "wss://openspeech.bytedance.com/api/v3/tts/bidirection"
DEFAULT_ENV_FILE = Path.home() / ".config" / "content-studio" / "volcengine-tts.env"


class EventType(IntEnum):
    StartConnection = 1
    FinishConnection = 2
    ConnectionStarted = 50
    ConnectionFailed = 51
    ConnectionFinished = 52
    StartSession = 100
    CancelSession = 101
    FinishSession = 102
    SessionStarted = 150
    SessionCanceled = 151
    SessionFinished = 152
    SessionFailed = 153
    UsageResponse = 154
    TaskRequest = 200
    UpdateConfig = 201
    AudioMuted = 250
    TTSSentenceStart = 350
    TTSSentenceEnd = 351
    TTSResponse = 352
    TTSEnded = 359


class MsgType(IntEnum):
    FullClientRequest = 0b0001
    AudioOnlyClient = 0b0010
    FullServerResponse = 0b1001
    AudioOnlyServer = 0b1011
    FrontEndResultServer = 0b1100
    Error = 0b1111


class MsgFlag(IntEnum):
    NoSeq = 0
    PositiveSeq = 0b0001
    LastNoSeq = 0b0010
    NegativeSeq = 0b0011
    WithEvent = 0b0100


@dataclass
class Message:
    msg_type: int
    flag: int
    event: int = 0
    session_id: str = ""
    connect_id: str = ""
    sequence: int = 0
    error_code: int = 0
    payload: bytes = b""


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


def ratio_to_rate(value: float) -> int:
    return max(-50, min(100, round((value - 1.0) * 100)))


def pack_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack(">I", len(raw)) + raw


def unpack_string(data: bytes, offset: int) -> tuple[str, int]:
    if offset + 4 > len(data):
        return "", offset
    length = struct.unpack_from(">I", data, offset)[0]
    offset += 4
    raw = data[offset : offset + length]
    offset += length
    return raw.decode("utf-8", errors="replace"), offset


def marshal(
    event: EventType,
    payload: bytes = b"{}",
    session_id: str = "",
    msg_type: MsgType = MsgType.FullClientRequest,
) -> bytes:
    header = bytes(
        [
            (1 << 4) | 1,  # version 1, 4-byte header
            (int(msg_type) << 4) | int(MsgFlag.WithEvent),
            (1 << 4) | 0,  # JSON, no compression
            0,
        ]
    )
    body = struct.pack(">i", int(event))
    if event not in (EventType.StartConnection, EventType.FinishConnection):
        body += pack_string(session_id)
    body += struct.pack(">I", len(payload)) + payload
    return header + body


def unmarshal(data: bytes) -> Message:
    if len(data) < 4:
        raise ValueError("message too short")
    msg_type = data[1] >> 4
    flag = data[1] & 0x0F
    header_size = (data[0] & 0x0F) * 4
    offset = header_size

    sequence = 0
    error_code = 0
    if msg_type in (
        MsgType.FullClientRequest,
        MsgType.FullServerResponse,
        MsgType.FrontEndResultServer,
        MsgType.AudioOnlyClient,
        MsgType.AudioOnlyServer,
    ) and flag in (MsgFlag.PositiveSeq, MsgFlag.NegativeSeq):
        sequence = struct.unpack_from(">i", data, offset)[0]
        offset += 4
    elif msg_type == MsgType.Error:
        error_code = struct.unpack_from(">I", data, offset)[0]
        offset += 4

    event = 0
    session_id = ""
    connect_id = ""
    if flag & MsgFlag.WithEvent:
        event = struct.unpack_from(">i", data, offset)[0]
        offset += 4
        if event not in (
            EventType.StartConnection,
            EventType.FinishConnection,
            EventType.ConnectionStarted,
            EventType.ConnectionFailed,
            EventType.ConnectionFinished,
        ):
            session_id, offset = unpack_string(data, offset)
        if event in (
            EventType.ConnectionStarted,
            EventType.ConnectionFailed,
            EventType.ConnectionFinished,
        ):
            connect_id, offset = unpack_string(data, offset)

    payload_len = struct.unpack_from(">I", data, offset)[0] if offset + 4 <= len(data) else 0
    offset += 4
    payload = data[offset : offset + payload_len] if payload_len else b""
    return Message(msg_type, flag, event, session_id, connect_id, sequence, error_code, payload)


async def wait_for_event(websocket, expected: EventType) -> Message:
    while True:
        msg = unmarshal(await websocket.recv())
        if msg.msg_type == MsgType.Error:
            raise RuntimeError(f"server error {msg.error_code}; provider body withheld")
        if msg.event in (EventType.ConnectionFailed, EventType.SessionFailed):
            raise RuntimeError(f"event {msg.event}; provider body withheld")
        if msg.event == expected:
            return msg


def build_request(args: argparse.Namespace, text: str | None = None) -> dict:
    req_params: dict = {
        "speaker": args.voice,
        "audio_params": {
            "format": args.format,
            "sample_rate": args.sample_rate,
            "speech_rate": ratio_to_rate(args.speed),
        },
        "additions": json.dumps(
            {
                "enable_language_detector": True,
                "disable_markdown_filter": False,
            },
            ensure_ascii=False,
        ),
    }
    if args.context_text:
        req_params["context_texts"] = args.context_text
    if text is not None:
        req_params["text"] = text
    return {
        "user": {"uid": "content-studio"},
        "req_params": req_params,
    }


async def synthesize(args: argparse.Namespace) -> dict:
    try:
        import websockets
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The WebSocket route requires the 'websockets' package. "
            "Use a Python environment that provides it or run the V3 SSE script."
        ) from exc
    env = parse_env(Path(args.env_file).expanduser())
    api_key = env.get("VOLC_TTS_API_KEY") or os.environ.get("VOLC_TTS_API_KEY")
    if not api_key:
        raise RuntimeError("Missing VOLC_TTS_API_KEY")

    headers = {
        "X-Api-Key": api_key,
        "X-Api-Resource-Id": args.resource_id,
        "X-Api-Connect-Id": str(uuid.uuid4()),
        "X-Control-Require-Usage-Tokens-Return": "*",
    }
    audio = bytearray()
    events: list[int] = []
    session_id = str(uuid.uuid4())

    async with websockets.connect(URL, additional_headers=headers, max_size=10 * 1024 * 1024) as ws:
        logid = ws.response.headers.get("x-tt-logid") or ws.response.headers.get("X-Tt-Logid")

        await ws.send(marshal(EventType.StartConnection))
        events.append((await wait_for_event(ws, EventType.ConnectionStarted)).event)

        start_payload = json.dumps(
            {"event": int(EventType.StartSession), **build_request(args)},
            ensure_ascii=False,
        ).encode("utf-8")
        await ws.send(marshal(EventType.StartSession, start_payload, session_id=session_id))
        events.append((await wait_for_event(ws, EventType.SessionStarted)).event)

        chunks = list(args.text) if args.stream_chars else [args.text]
        for chunk in chunks:
            task_payload = json.dumps(
                {"event": int(EventType.TaskRequest), **build_request(args, chunk)},
                ensure_ascii=False,
            ).encode("utf-8")
            await ws.send(marshal(EventType.TaskRequest, task_payload, session_id=session_id))
            if args.stream_chars:
                await asyncio.sleep(args.chunk_delay_ms / 1000)

        await ws.send(marshal(EventType.FinishSession, session_id=session_id))

        while True:
            msg = unmarshal(await ws.recv())
            events.append(msg.event)
            if msg.msg_type == MsgType.AudioOnlyServer:
                audio.extend(msg.payload)
            elif msg.msg_type == MsgType.Error:
                raise RuntimeError(f"server error {msg.error_code}; provider body withheld")
            elif msg.event == EventType.SessionFinished:
                break
            elif msg.event == EventType.SessionFailed:
                raise RuntimeError("TTS session failed; provider body withheld")

        await ws.send(marshal(EventType.FinishConnection))
        await wait_for_event(ws, EventType.ConnectionFinished)

    if not audio:
        raise RuntimeError("No audio received")
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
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
    synthesis_output.write_bytes(audio)
    mastering = None
    try:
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
    finally:
        if temporary_raw is not None:
            temporary_raw.unlink(missing_ok=True)
    return {
        "ok": True,
        "path": str(output),
        "bytes": len(audio),
        "resource_id": args.resource_id,
        "voice": args.voice,
        "format": args.format,
        "sample_rate": args.sample_rate,
        "speed": args.speed,
        "events": sorted(set(int(e) for e in events if e)),
        "logid": logid,
        "mastering": mastering,
        "raw_path": str(synthesis_output) if args.raw_output else None,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Test Volcengine Doubao TTS V3 bidirectional WebSocket.")
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--env-file", default=str(DEFAULT_ENV_FILE))
    parser.add_argument("--resource-id", default="seed-tts-2.0")
    parser.add_argument("--voice", default="zh_female_xiaohe_uranus_bigtts")
    parser.add_argument("--context-text", action="append", default=None)
    parser.add_argument("--format", default="mp3")
    parser.add_argument("--sample-rate", type=int, default=44100)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--stream-chars", action="store_true")
    parser.add_argument("--chunk-delay-ms", type=float, default=5.0)
    parser.add_argument("--mastering-preset", choices=["none", "enhanced", "quiet-bed"], default="none", help="Post-process with preset ③ or ⑤; WAV output is recommended.")
    parser.add_argument("--bed", help="Music bed for --mastering-preset quiet-bed.")
    parser.add_argument("--mastering-lufs", type=float, default=-16.0)
    parser.add_argument("--mastering-true-peak", type=float, default=-1.5)
    parser.add_argument("--bed-gain-db", type=float, default=-24.0)
    parser.add_argument("--raw-output", help="Optional path to retain the unmastered API response.")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.dry_run:
        print(json.dumps({
            "ok": True,
            "dry_run": True,
            "resource_id": args.resource_id,
            "voice": args.voice,
            "format": args.format,
            "sample_rate": args.sample_rate,
            "text_characters": len(args.text),
            "output": str(Path(args.output).expanduser()),
        }, ensure_ascii=False, indent=2))
        return 0
    if args.mastering_preset == "quiet-bed" and not args.bed:
        print(json.dumps({"ok": False, "error": "--mastering-preset quiet-bed requires --bed"}, ensure_ascii=False), file=sys.stderr)
        return 2
    if args.mastering_preset != "quiet-bed" and args.bed:
        print(json.dumps({"ok": False, "error": "--bed is only valid with --mastering-preset quiet-bed"}, ensure_ascii=False), file=sys.stderr)
        return 2
    try:
        result = asyncio.run(synthesize(args))
    except (RuntimeError, MasteringError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
