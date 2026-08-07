#!/usr/bin/env python3
"""Generate validated Rhubarb phonetic mouth cues with a local binary."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


ALLOWED_VALUES = set("ABCDEFGHX")


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def resolve_local_binary(explicit: str | None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("RHUBARB_BIN"):
        candidates.append(Path(os.environ["RHUBARB_BIN"]).expanduser())
    path_binary = shutil.which("rhubarb")
    if path_binary:
        candidates.append(Path(path_binary))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate.resolve()
    return None


def validate_payload(payload: dict[str, Any]) -> tuple[int, float | None]:
    cues = payload.get("mouthCues")
    if not isinstance(cues, list) or not cues:
        raise ValueError("Rhubarb output has no mouthCues")

    previous_end = -1.0
    for index, cue in enumerate(cues):
        if not isinstance(cue, dict):
            raise ValueError(f"mouthCues[{index}] is not an object")
        value = cue.get("value")
        start = cue.get("start")
        end = cue.get("end")
        if value not in ALLOWED_VALUES:
            raise ValueError(f"mouthCues[{index}] has unsupported value: {value!r}")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            raise ValueError(f"mouthCues[{index}] has invalid timing")
        if start < 0 or end <= start:
            raise ValueError(f"mouthCues[{index}] has invalid interval: {start}..{end}")
        if start < previous_end - 1e-6:
            raise ValueError(f"mouthCues[{index}] overlaps the previous cue")
        previous_end = float(end)

    metadata = payload.get("metadata")
    duration = metadata.get("duration") if isinstance(metadata, dict) else None
    if not isinstance(duration, (int, float)):
        duration = None
    return len(cues), float(duration) if duration is not None else None


def local_generate(
    binary: Path,
    audio: Path,
    output: Path,
    dialog: Path | None,
) -> None:
    command = [str(binary), "-r", "phonetic", "-f", "json", "-o", str(output)]
    if dialog:
        command.extend(["-d", str(dialog)])
    command.append(str(audio))
    run(command)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate Rhubarb A-H/X mouth cues with the phonetic recognizer."
    )
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--dialog", type=Path, help="Optional narration transcript")
    parser.add_argument("--rhubarb-bin", help="Explicit local Rhubarb binary")
    args = parser.parse_args()

    audio = args.audio.expanduser().resolve()
    output = args.output.expanduser().resolve()
    dialog = args.dialog.expanduser().resolve() if args.dialog else None
    if not audio.is_file():
        parser.error(f"audio file does not exist: {audio}")
    if dialog and not dialog.is_file():
        parser.error(f"dialog file does not exist: {dialog}")
    output.parent.mkdir(parents=True, exist_ok=True)

    local_binary = resolve_local_binary(args.rhubarb_bin)
    if local_binary is None:
        parser.error("no executable Rhubarb binary found; pass --rhubarb-bin, set RHUBARB_BIN, or add rhubarb to PATH")

    execution = "local"
    with tempfile.TemporaryDirectory(prefix="robot-presenter-cues-") as temp_dir:
        raw_output = Path(temp_dir) / "mouth-cues.json"
        try:
            local_generate(local_binary, audio, raw_output, dialog)
        except subprocess.CalledProcessError as error:
            stderr = (error.stderr or "").strip()
            raise SystemExit(
                f"Rhubarb execution failed ({execution}): {stderr or error}"
            ) from error

        payload = json.loads(raw_output.read_text(encoding="utf-8"))
        cue_count, duration = validate_payload(payload)
        output.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(
        json.dumps(
            {
                "execution": execution,
                "audio": str(audio),
                "output": str(output),
                "cue_count": cue_count,
                "duration": duration,
                "recognizer": "phonetic",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
