#!/usr/bin/env python3
"""Master Doubao TTS for short-video voiceover.

Preset ``enhanced`` is the accepted voice-only preset ③. Preset
``quiet-bed`` is preset ⑤ and adds a very quiet, voice-ducked music bed.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


class MasteringError(RuntimeError):
    pass


VOICE_PRE = (
    "highpass=f=80,"
    "equalizer=f=220:t=q:w=1.2:g=-3,"
    "equalizer=f=3200:t=q:w=1.5:g=3,"
    "equalizer=f=10000:t=q:w=1.0:g=2,"
    "acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2,"
    "asplit=2[vc][vc_sc]"
)
VOICE_DEESS = "[vc_sc]highpass=f=5500[vc_schp]"
VOICE_DEESS_MIX = (
    "[vc][vc_schp]sidechaincompress="
    "threshold=-15dB:ratio=3.5:attack=5:release=60"
)


def _loudnorm_json(stderr: str) -> dict[str, Any] | None:
    matches = re.findall(r'\{[\s\S]*?"input_i"[\s\S]*?\}', stderr)
    for raw in reversed(matches):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            continue
    return None


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        tail = result.stderr[-1600:].strip()
        raise MasteringError(f"ffmpeg failed ({result.returncode}): {tail}")
    return result


def _graph(preset: str, loudnorm: str, bed_gain_db: float) -> str:
    limiter = "alimiter=limit=0.96:level=false[out]"
    if preset == "enhanced":
        return ";".join(
            [
                f"[0:a]{VOICE_PRE}",
                VOICE_DEESS,
                f"{VOICE_DEESS_MIX},{loudnorm},{limiter}",
            ]
        )
    if preset == "quiet-bed":
        return ";".join(
            [
                f"[0:a]{VOICE_PRE}",
                VOICE_DEESS,
                f"{VOICE_DEESS_MIX},asplit=2[vo_mix][vo_duck]",
                "[1:a]equalizer=f=2500:t=q:w=1.5:g=-4,"
                "equalizer=f=1000:t=q:w=1:g=-2[mus_pk]",
                "[mus_pk][vo_duck]sidechaincompress="
                "threshold=-25dB:ratio=4:attack=30:release=400,"
                f"volume={bed_gain_db}dB[mus_final]",
                "[vo_mix][mus_final]amix=inputs=2:duration=first:normalize=0,"
                f"{loudnorm},{limiter}",
            ]
        )
    raise MasteringError(f"Unknown mastering preset: {preset}")


def _verify(ffmpeg: str, output: Path, lufs: float, true_peak: float) -> dict[str, Any]:
    result = _run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            "-i",
            str(output),
            "-af",
            f"loudnorm=I={lufs}:TP={true_peak}:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ]
    )
    measured = _loudnorm_json(result.stderr) or {}
    def number(key: str) -> float | None:
        try:
            return float(measured[key])
        except (KeyError, TypeError, ValueError):
            return None

    return {
        "integrated_lufs": number("input_i"),
        "true_peak_db": number("input_tp"),
        "loudness_range_lu": number("input_lra"),
    }


def master_audio(
    voice: Path,
    output: Path,
    *,
    preset: str = "enhanced",
    bed: Path | None = None,
    lufs: float = -16.0,
    true_peak: float = -1.5,
    bed_gain_db: float = -24.0,
) -> dict[str, Any]:
    """Apply accepted preset ③ or ⑤ and return machine-readable metrics."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise MasteringError("ffmpeg is required but was not found in PATH.")
    voice = voice.expanduser().resolve()
    output = output.expanduser().resolve()
    if not voice.exists():
        raise MasteringError(f"Voice input does not exist: {voice}")
    if preset == "quiet-bed":
        if bed is None:
            raise MasteringError("Preset quiet-bed requires --bed.")
        bed = bed.expanduser().resolve()
        if not bed.exists():
            raise MasteringError(f"Music bed does not exist: {bed}")
    elif bed is not None:
        raise MasteringError("--bed is only valid with preset quiet-bed.")
    if output == voice:
        raise MasteringError("Output must differ from the raw voice input.")
    output.parent.mkdir(parents=True, exist_ok=True)

    inputs = ["-i", str(voice)]
    if bed is not None:
        inputs += ["-i", str(bed)]
    first_norm = f"loudnorm=I={lufs}:TP={true_peak}:LRA=11:print_format=json"
    first = _run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            *inputs,
            "-filter_complex",
            _graph(preset, first_norm, bed_gain_db),
            "-map",
            "[out]",
            "-f",
            "null",
            "-",
        ]
    )
    measured = _loudnorm_json(first.stderr)
    if not measured:
        raise MasteringError("Could not parse the first-pass loudnorm measurement.")

    second_norm = (
        f"loudnorm=I={lufs}:TP={true_peak}:LRA=11:"
        f"measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
        f"measured_LRA={measured['input_lra']}:"
        f"measured_thresh={measured['input_thresh']}:"
        f"offset={measured['target_offset']}:linear=true"
    )
    _run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            "-y",
            *inputs,
            "-filter_complex",
            _graph(preset, second_norm, bed_gain_db),
            "-map",
            "[out]",
            "-ar",
            "48000",
            str(output),
        ]
    )
    result = {
        "preset": preset,
        "path": str(output),
        "bytes": output.stat().st_size,
        "target_lufs": lufs,
        "target_true_peak_db": true_peak,
        "bed": str(bed) if bed else None,
        "bed_gain_db": bed_gain_db if bed else None,
    }
    result.update(_verify(ffmpeg, output, lufs, true_peak))
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply Doubao voiceover mastering preset ③ (enhanced) or ⑤ (quiet bed)."
    )
    parser.add_argument("voice", help="Raw TTS audio input.")
    parser.add_argument("output", help="Mastered output; WAV is recommended.")
    parser.add_argument("--preset", choices=["enhanced", "quiet-bed"], default="enhanced")
    parser.add_argument("--bed", help="Music bed; required by quiet-bed.")
    parser.add_argument("--lufs", type=float, default=-16.0)
    parser.add_argument("--true-peak", type=float, default=-1.5)
    parser.add_argument("--bed-gain-db", type=float, default=-24.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = master_audio(
            Path(args.voice),
            Path(args.output),
            preset=args.preset,
            bed=Path(args.bed) if args.bed else None,
            lufs=args.lufs,
            true_peak=args.true_peak,
            bed_gain_db=args.bed_gain_db,
        )
    except MasteringError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
