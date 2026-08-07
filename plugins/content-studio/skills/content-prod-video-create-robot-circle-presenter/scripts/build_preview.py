#!/usr/bin/env python3
"""Build a self-contained local review page for the robot presenter."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets/preview/template.html"
ROBOT = SKILL_DIR / "assets/robot-base-clean.png"
ALLOWED_VALUES = set("ABCDEFGHX")


def safe_name(name: str) -> str:
    sanitized = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")
    return sanitized or "voiceover.wav"


def resolve_output(output: Path) -> tuple[Path, Path, str]:
    output = output.expanduser().resolve()
    if output.suffix.lower() == ".html":
        html_path = output
        assets_dir = output.parent / f"{output.stem}-assets"
        assets_url = assets_dir.name
    else:
        html_path = output / "index.html"
        assets_dir = output / "assets"
        assets_url = "assets"
    return html_path, assets_dir, assets_url


def validate_cues(payload: dict) -> list[dict]:
    cues = payload.get("mouthCues")
    if not isinstance(cues, list) or not cues:
        raise ValueError("cues JSON has no mouthCues")
    previous_end = -1.0
    for index, cue in enumerate(cues):
        if cue.get("value") not in ALLOWED_VALUES:
            raise ValueError(f"mouthCues[{index}] has an unsupported value")
        start, end = cue.get("start"), cue.get("end")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
            raise ValueError(f"mouthCues[{index}] has invalid timing")
        if start < previous_end - 1e-6 or end <= start:
            raise ValueError(f"mouthCues[{index}] is out of order")
        previous_end = float(end)
    return cues


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a local robot presenter HTML review page.")
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--cues", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    audio = args.audio.expanduser().resolve()
    cues_path = args.cues.expanduser().resolve()
    if not audio.is_file():
        parser.error(f"audio file does not exist: {audio}")
    if not cues_path.is_file():
        parser.error(f"cues file does not exist: {cues_path}")

    payload = json.loads(cues_path.read_text(encoding="utf-8"))
    cues = validate_cues(payload)
    html_path, assets_dir, assets_url = resolve_output(args.output)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    audio_name = safe_name(audio.name)
    shutil.copy2(audio, assets_dir / audio_name)
    shutil.copy2(ROBOT, assets_dir / "robot-base-clean.png")
    (assets_dir / "mouth-cues.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    embedded_cues = json.dumps(cues, ensure_ascii=False).replace("<", "\\u003c")
    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("__AUDIO_URL__", f"{assets_url}/{audio_name}")
    html = html.replace("__ROBOT_URL__", f"{assets_url}/robot-base-clean.png")
    html = html.replace("__CUES_JSON__", embedded_cues)
    html_path.write_text(html, encoding="utf-8")

    print(
        json.dumps(
            {
                "html": str(html_path),
                "assets": str(assets_dir),
                "cue_count": len(cues),
                "audio": str(assets_dir / audio_name),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
