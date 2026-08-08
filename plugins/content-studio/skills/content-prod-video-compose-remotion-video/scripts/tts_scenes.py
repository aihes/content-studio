#!/usr/bin/env python3
"""Batch-generate per-scene Doubao TTS narration and emit audio-driven scene timings.

For each non-empty line in a script file, synthesize one MP3 via the doubao-tts
sister skill, measure its duration with ffprobe, and compute Remotion frame
counts so each scene's length is driven by its narration. Emits scenes.json that
Root.tsx / the timeline can consume directly.

This script only orchestrates; it delegates speech synthesis to the doubao-tts
skill and never re-implements it.

Example:
  python3 tts_scenes.py --script scenes.txt --outdir public/audio --fps 30
  # scenes.txt:
  #   用代码，也能做出一条视频。
  #   先说 Lottie。它就是动画版的 JSON。
"""
import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

PLUGIN_SKILLS = Path(__file__).resolve().parents[2]
DEFAULT_DOUBAO = str(
    PLUGIN_SKILLS
    / "content-prod-voice-doubao-tts-generation"
    / "scripts"
    / "synthesize-volcengine-tts.py"
)
DEFAULT_ENV = os.path.expanduser("~/.config/content-studio/volcengine-tts.env")
IGNORED_TTS_DEFAULTS = {
    "VOLC_TTS_RESOURCE_ID",
    "VOLC_TTS_VOICE",
    "VOLC_TTS_SPEAKER",
    "VOLC_TTS_MODEL",
    "VOLC_TTS_EMOTION",
}


def parse_env_file(path: str) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path or path == "/dev/null" or not os.path.isfile(path):
        return values
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip("'\"")
    return values


def duration_seconds(ffprobe: str, path: str) -> float:
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        text=True,
    )
    return float(out.strip())


def public_relative_outdir(outdir: str) -> str:
    """Return the staticFile()-relative directory for an output folder."""
    norm = os.path.normpath(outdir)
    marker = f"{os.sep}public{os.sep}"
    if marker in norm:
        return norm.split(marker, 1)[1].strip(os.sep)
    if norm.endswith(f"{os.sep}public") or norm == "public":
        return ""
    if not os.path.isabs(norm):
        if norm.startswith(f"public{os.sep}"):
            return norm[len(f"public{os.sep}"):]
        return norm
    return os.path.basename(norm)


def synth(args, text: str, out: str) -> None:
    child_env = os.environ.copy()
    for key, value in parse_env_file(args.env_file).items():
        if key not in IGNORED_TTS_DEFAULTS and key not in child_env:
            child_env[key] = value

    cmd = [
        sys.executable, args.doubao_script,
        "--text", text,
        "--output", out,
        "--env-file", "/dev/null",
        "--api-version", "v3-sse",
        "--resource-id", args.resource_id,
        "--voice", args.voice,
        "--speed", str(args.speed),
        "--sample-rate", "44100",
        "--format", "mp3",
    ]
    if args.model:
        cmd.extend(["--model", args.model])
    if args.emotion:
        cmd.extend(["--emotion", args.emotion])
    if args.emotion_scale is not None:
        cmd.extend(["--emotion-scale", str(args.emotion_scale)])
    for context in args.context_text:
        cmd.extend(["--context-text", context])
    subprocess.run(cmd, check=True, capture_output=True, text=True, env=child_env)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--script", required=True, help="script file; one narration line per scene (blanks skipped)")
    ap.add_argument("--outdir", help="where to write sceneN.mp3; defaults under CONTENT_STUDIO_OUTPUT_DIR")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--tail", type=int, default=10, help="tail padding frames added per scene")
    ap.add_argument("--resource-id", default="seed-tts-2.0", help="Doubao resource id")
    ap.add_argument("--voice", default="zh_female_xiaohe_uranus_bigtts", help="Doubao voice id")
    ap.add_argument("--model", default="seed-tts-2.0-standard", help="Doubao model")
    ap.add_argument("--speed", type=float, default=1.0, help="0.92-0.96 calm, 0.98-1.04 explainer, 1.08+ energetic")
    ap.add_argument("--emotion", default="", help="optional emotion for supported voices")
    ap.add_argument("--emotion-scale", type=int, default=None)
    ap.add_argument(
        "--context-text",
        action="append",
        default=None,
        help="optional context_texts item; may be repeated",
    )
    ap.add_argument("--doubao-script", default=DEFAULT_DOUBAO, help="path to doubao synthesize-volcengine-tts.py")
    ap.add_argument("--env-file", default=DEFAULT_ENV, help="volcengine-tts.env with the API key")
    ap.add_argument("--ffprobe", default="ffprobe")
    ap.add_argument("--emit", help="output JSON path; defaults beside the generated audio directory")
    args = ap.parse_args()

    output_root = Path(
        os.environ.get(
            "CONTENT_STUDIO_OUTPUT_DIR",
            Path.cwd() / "outputs" / "content-studio" / "content-prod-video-compose-remotion-video",
        )
    ).expanduser().resolve()
    args.outdir = str(Path(args.outdir).expanduser().resolve()) if args.outdir else str(output_root / "audio")
    args.emit = str(Path(args.emit).expanduser().resolve()) if args.emit else str(output_root / "scenes.json")

    if not os.path.isfile(args.doubao_script):
        sys.exit(f"doubao script not found: {args.doubao_script}\ninstall content-prod-voice-doubao-tts-generation first")
    if args.context_text is None:
        args.context_text = ["用自然、清晰、克制的中文视频讲解语气来说"]

    os.makedirs(args.outdir, exist_ok=True)
    with open(args.script, encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]
    if not lines:
        sys.exit("no non-empty lines in script file")

    rel = public_relative_outdir(args.outdir)

    scenes = []
    cur = 0
    for i, text in enumerate(lines, 1):
        fname = f"scene{i}.mp3"
        out = os.path.join(args.outdir, fname)
        print(f"[{i}/{len(lines)}] synthesizing scene audio", file=sys.stderr, flush=True)
        synth(args, text, out)
        sec = duration_seconds(args.ffprobe, out)
        frames = math.ceil(sec * args.fps) + args.tail
        src = f"{rel}/{fname}" if rel else fname
        scenes.append({
            "n": i,
            "audio": src,                 # staticFile()-relative, e.g. "audio/scene1.mp3"
            "text": text,
            "seconds": round(sec, 3),
            "durationInFrames": frames,
            "from": cur,
        })
        cur += frames

    with open(args.emit, "w", encoding="utf-8") as f:
        json.dump({"fps": args.fps, "totalFrames": cur, "scenes": scenes}, f, ensure_ascii=False, indent=2)

    print(
        json.dumps(
            {
                "ok": True,
                "scene_count": len(scenes),
                "total_frames": cur,
                "duration_seconds": round(cur / args.fps, 3),
                "output": args.emit,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
