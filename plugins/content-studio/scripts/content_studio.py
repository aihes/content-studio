#!/usr/bin/env python3
"""Public doctor, setup, and isolated script runner for Content Studio."""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


VERSION = "0.2.0"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = PLUGIN_ROOT / "skills"
RUNTIME_SOURCE = PLUGIN_ROOT / "runtime"
RUNTIME_HOME = Path.home() / ".local" / "share" / "content-studio" / VERSION
CONFIG_HOME = Path.home() / ".config" / "content-studio"
DEFAULT_OUTPUT_ROOT = Path.cwd() / "outputs" / "content-studio"

CONFIG_FILES = {
    "media-assets": "media-assets.env",
    "social-research": "social-research.env",
    "volcengine-tts": "volcengine-tts.env",
    "volcengine-ai-music": "volcengine-ai-music.env",
    "seedance": "seedance.env",
    "shengsuanyun": "shengsuanyun.env",
    "lark-groups": "lark-groups.json",
}

SKILL_TOOLS = {
    "content-asset-video-video-highlight-skill": ("ffmpeg", "ffprobe"),
    "content-asset-x-toolkit": ("node",),
    "content-asset-youtube-toolkit": ("yt-dlp", "ffmpeg", "ffprobe"),
    "content-prod-img-social-card-maker": ("node", "playwright", "chromium"),
    "content-prod-music-doubao-music-generation": ("ffmpeg", "ffprobe"),
    "content-prod-video-create-robot-circle-presenter": ("ffmpeg", "ffprobe", "rhubarb"),
    "content-prod-video-gamified-tutorial-video": ("ffmpeg", "ffprobe"),
    "content-prod-video-high-quality-ai-short-video": ("ffmpeg", "ffprobe"),
    "content-prod-video-remotion-lottie-video": ("node", "ffmpeg", "ffprobe"),
    "content-prod-video-retro-pixel-explainer-video": ("ffmpeg", "ffprobe"),
    "content-prod-video-seedance-video-generation": ("ffmpeg", "ffprobe"),
    "content-prod-video-shape-morph-animation": ("ffmpeg", "ffprobe"),
    "content-prod-video-whiteboard-explainer-video": ("ffmpeg", "ffprobe"),
    "content-prod-voice-doubao-tts-generation": ("ffmpeg", "ffprobe"),
}

REDACTIONS = (
    (re.compile(r"(?i)(authorization\s*[:=]\s*)([^\s,}\]]+)"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:api[_-]?key|access[_-]?token|secret|cookie|password)\s*[:=]\s*)[^\s,}\]]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(bearer[; ]+)[A-Za-z0-9._~+\-/=]+"), r"\1[REDACTED]"),
    (re.compile(r"https?://[^\s]+\?[^\s]+"), "[REDACTED_SIGNED_URL]"),
)


def redact(value: str, limit: int = 8000) -> str:
    text = value
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    if len(text) > limit:
        text = text[:limit] + "...[truncated]"
    return text


def emit(payload: dict[str, Any], *, error: bool = False) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2), file=sys.stderr if error else sys.stdout)
    return 1 if error else 0


def command_version(name: str) -> dict[str, Any]:
    executable = shutil.which(name)
    result: dict[str, Any] = {"available": bool(executable), "path": executable}
    if not executable:
        return result
    version_args = {
        "python3": ["--version"],
        "node": ["--version"],
        "npm": ["--version"],
        "ffmpeg": ["-version"],
        "ffprobe": ["-version"],
        "yt-dlp": ["--version"],
        "rhubarb": ["--version"],
    }.get(name, ["--version"])
    try:
        proc = subprocess.run(
            [executable, *version_args],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        line = (proc.stdout or proc.stderr).splitlines()
        result["version"] = redact(line[0], 240) if line else "unknown"
    except (OSError, subprocess.TimeoutExpired):
        result["version"] = "unknown"
    return result


def playwright_status() -> dict[str, Any]:
    local = RUNTIME_HOME / "node_modules" / ".bin" / "playwright"
    path = str(local) if local.is_file() else shutil.which("playwright")
    return {"available": bool(path), "path": path}


def chromium_status() -> dict[str, Any]:
    roots = [
        RUNTIME_HOME / "browsers",
        Path.home() / "Library" / "Caches" / "ms-playwright",
        Path.home() / ".cache" / "ms-playwright",
    ]
    matches: list[str] = []
    for root in roots:
        if not root.is_dir():
            continue
        for candidate in root.glob("chromium*"):
            matches.append(str(candidate))
    return {"available": bool(matches), "locations": matches[:6]}


def font_status() -> dict[str, Any]:
    candidates = [
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        Path("/Library/Fonts/NotoSansCJK-Regular.ttc"),
    ]
    found = [str(path) for path in candidates if path.exists()]
    return {"available": bool(found), "paths": found}


def writable_status(path: Path) -> dict[str, Any]:
    candidate = path
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    return {
        "path": str(path),
        "checked_parent": str(candidate),
        "writable": candidate.exists() and os.access(candidate, os.W_OK),
    }


def doctor(args: argparse.Namespace) -> int:
    if args.skill and not (SKILLS_ROOT / args.skill / "SKILL.md").is_file():
        return emit({"ok": False, "error": f"Unknown skill: {args.skill}"}, error=True)

    tools = {name: command_version(name) for name in ("python3", "node", "npm", "ffmpeg", "ffprobe", "yt-dlp", "rhubarb")}
    tools["playwright"] = playwright_status()
    tools["chromium"] = chromium_status()
    required = set(SKILL_TOOLS.get(args.skill, ())) if args.skill else {"python3"}
    missing_required = sorted(name for name in required if not tools[name]["available"])
    output = writable_status(DEFAULT_OUTPUT_ROOT / (args.skill or "doctor"))
    configs = {name: {"path": str(CONFIG_HOME / filename), "exists": (CONFIG_HOME / filename).is_file()} for name, filename in CONFIG_FILES.items()}
    payload = {
        "ok": not missing_required and output["writable"] and platform.system() == "Darwin",
        "plugin_version": VERSION,
        "target": "macOS",
        "platform": platform.platform(),
        "skill": args.skill,
        "runtime": {"path": str(RUNTIME_HOME), "exists": RUNTIME_HOME.is_dir()},
        "tools": tools,
        "font": font_status(),
        "config": configs,
        "output": output,
        "required_tools": sorted(required),
        "missing_required": missing_required,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Content Studio {VERSION} doctor: {'ready' if payload['ok'] else 'attention required'}")
        for name, status in tools.items():
            print(f"- {name}: {'ok' if status['available'] else 'missing'}")
        if missing_required:
            print(f"Missing for selected scope: {', '.join(missing_required)}")
    return 0


def setup_commands(profile: str) -> list[list[str]]:
    python = RUNTIME_HOME / "python" / "bin" / "python"
    commands = [
        [sys.executable, "-m", "venv", str(RUNTIME_HOME / "python")],
        [str(python), "-m", "pip", "install", "--disable-pip-version-check", "--requirement", str(RUNTIME_SOURCE / "requirements-minimal.lock")],
    ]
    if profile in {"media", "all"}:
        commands.append([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--requirement", str(RUNTIME_SOURCE / "requirements-media.lock")])
        commands.append(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--prefix", str(RUNTIME_HOME)])
        commands.append([str(RUNTIME_HOME / "node_modules" / ".bin" / "playwright"), "install", "chromium"])
    return commands


def setup(args: argparse.Namespace) -> int:
    commands = setup_commands(args.profile)
    state_path = RUNTIME_HOME / "setup-state.json"
    if args.dry_run:
        return emit({"ok": True, "dry_run": True, "profile": args.profile, "runtime": str(RUNTIME_HOME), "commands": commands})

    if platform.system() != "Darwin":
        return emit({"ok": False, "error": "Content Studio 0.2.0 setup supports macOS only"}, error=True)
    if shutil.which("python3") is None:
        return emit({"ok": False, "error": "python3 is required on PATH"}, error=True)
    if args.profile in {"media", "all"} and shutil.which("npm") is None:
        return emit({"ok": False, "error": "npm is required on PATH for media/all"}, error=True)

    expected = {"version": VERSION, "profile": args.profile}
    if state_path.is_file():
        try:
            current = json.loads(state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            current = {}
        python_ready = (RUNTIME_HOME / "python" / "bin" / "python").is_file()
        media_ready = (RUNTIME_HOME / "node_modules" / ".bin" / "playwright").is_file()
        if current == expected and python_ready and (args.profile == "minimal" or media_ready):
            return emit({"ok": True, "profile": args.profile, "runtime": str(RUNTIME_HOME), "already_ready": True})

    RUNTIME_HOME.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RUNTIME_SOURCE / "package.json", RUNTIME_HOME / "package.json")
    shutil.copy2(RUNTIME_SOURCE / "package-lock.json", RUNTIME_HOME / "package-lock.json")
    env = os.environ.copy()
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(RUNTIME_HOME / "browsers")
    completed: list[list[str]] = []
    try:
        for command in commands:
            subprocess.run(command, check=True, env=env)
            completed.append(command)
    except (OSError, subprocess.CalledProcessError) as exc:
        return emit({"ok": False, "error": redact(str(exc)), "completed_steps": len(completed)}, error=True)
    state_path.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return emit({"ok": True, "profile": args.profile, "runtime": str(RUNTIME_HOME), "already_ready": False})


def run_script(args: argparse.Namespace) -> int:
    skill_root = (SKILLS_ROOT / args.skill).resolve()
    scripts_root = (skill_root / "scripts").resolve()
    if not (skill_root / "SKILL.md").is_file():
        return emit({"ok": False, "error": f"Unknown skill: {args.skill}"}, error=True)
    script_argument = Path(args.script)
    if script_argument.parts[:1] == ("scripts",):
        script_argument = Path(*script_argument.parts[1:])
    script = (scripts_root / script_argument).resolve()
    if scripts_root not in script.parents or not script.is_file():
        return emit({"ok": False, "error": "Script not found inside the selected skill"}, error=True)

    suffix = script.suffix.lower()
    if suffix == ".py":
        python = RUNTIME_HOME / "python" / "bin" / "python"
        if not python.is_file():
            return emit({"ok": False, "error": "Isolated runtime missing; run content-studio setup first"}, error=True)
        command = [str(python), str(script)]
    elif suffix in {".js", ".mjs"}:
        node = shutil.which("node")
        if not node:
            return emit({"ok": False, "error": "node is not available on PATH"}, error=True)
        command = [node, str(script)]
    elif suffix == ".sh":
        command = ["/bin/sh", str(script)]
    else:
        return emit({"ok": False, "error": f"Unsupported script type: {suffix}"}, error=True)

    script_args = list(args.script_args)
    if script_args[:1] == ["--"]:
        script_args = script_args[1:]
    output_dir = Path(args.output_dir).expanduser().resolve() if args.output_dir else (DEFAULT_OUTPUT_ROOT / args.skill).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CONTENT_STUDIO_OUTPUT_DIR"] = str(output_dir)
    env["CONTENT_STUDIO_CONFIG_HOME"] = str(CONFIG_HOME)
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(RUNTIME_HOME / "browsers")
    node_modules = RUNTIME_HOME / "node_modules"
    if node_modules.is_dir():
        env["NODE_PATH"] = str(node_modules)
        env["CONTENT_STUDIO_NODE_MODULES"] = str(node_modules)

    proc = subprocess.run([*command, *script_args], capture_output=True, text=True, env=env, check=False)
    stdout = redact(proc.stdout.strip())
    stderr = redact(proc.stderr.strip())
    if proc.returncode != 0:
        return emit(
            {
                "ok": False,
                "skill": args.skill,
                "script": args.script,
                "exit_code": proc.returncode,
                "error": stderr or stdout or "script failed",
            },
            error=True,
        )
    child: Any = stdout
    if stdout:
        try:
            child = json.loads(stdout)
        except json.JSONDecodeError:
            child = stdout
    return emit(
        {
            "ok": True,
            "skill": args.skill,
            "script": args.script,
            "exit_code": 0,
            "output_dir": str(output_dir),
            "result": child,
        }
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="content-studio")
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor_parser = subparsers.add_parser("doctor", help="Read-only dependency and configuration checks")
    doctor_parser.add_argument("--json", action="store_true")
    doctor_parser.add_argument("--skill")
    doctor_parser.set_defaults(func=doctor)

    setup_parser = subparsers.add_parser("setup", help="Install the isolated, versioned runtime")
    setup_parser.add_argument("--profile", choices=("minimal", "media", "all"), required=True)
    setup_parser.add_argument("--dry-run", action="store_true")
    setup_parser.set_defaults(func=setup)

    run_parser = subparsers.add_parser("run", help="Run a bundled Skill script through the isolated runtime")
    run_parser.add_argument("--output-dir")
    run_parser.add_argument("skill")
    run_parser.add_argument("script")
    run_parser.add_argument("script_args", nargs=argparse.REMAINDER)
    run_parser.set_defaults(func=run_script)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
