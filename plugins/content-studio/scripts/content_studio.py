#!/usr/bin/env python3
"""Public doctor, setup, and isolated script runner for Content Studio."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCRIPT_ROOT = Path(__file__).resolve().parent
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from asset_pack import AssetPackError, load_manifest, verify

VERSION = "0.3.1"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = PLUGIN_ROOT / "skills"
RUNTIME_SOURCE = PLUGIN_ROOT / "runtime"
RUNTIME_HOME = Path(
    os.environ.get("CONTENT_STUDIO_RUNTIME_HOME", Path.home() / ".local" / "share" / "content-studio" / VERSION)
).expanduser()
TOOLS_LOCK_PATH = RUNTIME_SOURCE / "tools.lock.json"
CONFIG_HOME = Path(
    os.environ.get("CONTENT_STUDIO_CONFIG_HOME", Path.home() / ".config" / "content-studio")
).expanduser()
REPOSITORY_ENV_FILE = (
    PLUGIN_ROOT.parents[1] / ".env"
    if PLUGIN_ROOT.parent.name == "plugins"
    else PLUGIN_ROOT / ".repository-env-disabled"
)
DEFAULT_OUTPUT_ROOT = Path.cwd() / "outputs" / "content-studio"

CONFIG_FILES = {
    "shared": ".env",
    "media-assets": "media-assets.env",
    "social-research": "social-research.env",
    "volcengine-tts": "volcengine-tts.env",
    "volcengine-ai-music": "volcengine-ai-music.env",
    "seedance": "seedance.env",
    "shengsuanyun": "shengsuanyun.env",
    "lark-groups": "lark-groups.json",
}

SKILL_CONFIG_FILES = {
    "content-asset-licensed-media-finder": "media-assets.env",
    "content-asset-x-toolkit": "social-research.env",
    "content-idea-china-social-radar": "social-research.env",
    "content-prod-model3d-seed3d-model-generation": "shengsuanyun.env",
    "content-prod-music-doubao-music-generation": "volcengine-ai-music.env",
    "content-prod-video-compose-remotion-video": "volcengine-tts.env",
    "content-prod-video-generate-seedance-shot": "seedance.env",
    "content-prod-voice-doubao-tts-generation": "volcengine-tts.env",
}

SKILL_ENV_KEYS = {
    "content-asset-licensed-media-finder": {
        "PEXELS_API_KEY",
        "PIXABAY_API_KEY",
        "COVERR_API_KEY",
        "UNSPLASH_ACCESS_KEY",
        "FREESOUND_API_KEY",
        "FREESOUND_OAUTH_TOKEN",
        "GIPHY_API_KEY",
        "MEDIA_ASSET_ENV",
    },
    "content-asset-x-toolkit": {
        "TWITTERAPI_IO_API_KEY",
        "TWITTERAPI_IO_BASE_URL",
        "CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN",
        "BROWSER_KITESURF_SKILL_DIR",
    },
    "content-idea-ai-news-radar": {
        "LARK_CLI_PROFILE",
    },
    "content-idea-china-social-radar": {
        "TIKHUB_API_KEY",
        "TIKHUB_BASE_URL",
    },
    "content-prod-model3d-seed3d-model-generation": {
        "BLENDER_BIN",
        "CONTENT_STUDIO_IMAGE_UPLOADER",
        "SSY_API_KEY",
        "SHENGSUANYUN_API_KEY",
    },
    "content-prod-music-doubao-music-generation": {
        "VOLCENGINE_ACCESS_KEY_ID",
        "VOLCENGINE_AI_MUSIC_ACCESS_KEY_ID",
        "VOLCENGINE_AI_MUSIC_CREATE_ACTION_POSTPAID",
        "VOLCENGINE_AI_MUSIC_CREATE_ACTION_PREPAID",
        "VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_POSTPAID",
        "VOLCENGINE_AI_MUSIC_CREATE_BGM_ACTION_PREPAID",
        "VOLCENGINE_AI_MUSIC_HOST",
        "VOLCENGINE_AI_MUSIC_QUERY_ACTION",
        "VOLCENGINE_AI_MUSIC_SECRET_ACCESS_KEY",
        "VOLCENGINE_AI_MUSIC_REGION",
        "VOLCENGINE_AI_MUSIC_SERVICE",
        "VOLCENGINE_AI_MUSIC_USAGE_ACTION",
        "VOLCENGINE_AI_MUSIC_VERSION",
        "VOLCENGINE_SECRET_ACCESS_KEY",
    },
    "content-prod-video-add-robot-presenter-overlay": {
        "RHUBARB_BIN",
    },
    "content-prod-video-create-gamified-tutorial": {
        "CONTENT_STUDIO_ASSET_LIBRARY",
        "CONTENT_STUDIO_RENDER_HOST",
    },
    "content-prod-video-compose-remotion-video": {
        "VOLC_TTS_API_VERSION",
        "VOLC_TTS_API_KEY",
        "VOLC_TTS_ACCESS_TOKEN",
        "VOLC_TTS_APPID",
        "VOLC_TTS_CLUSTER",
        "VOLC_TTS_RESOURCE_ID",
        "VOLC_TTS_MODEL",
        "VOLC_TTS_VOICE",
        "VOLC_TTS_SPEAKER",
        "VOLC_TTS_EMOTION",
    },
    "content-prod-video-generate-seedance-shot": {
        "ARK_API_KEY",
        "ARK_CONTENT_GENERATION_ENDPOINT",
        "SEEDANCE_DEFAULT_DURATION",
        "SEEDANCE_DEFAULT_RATIO",
        "SEEDANCE_DEFAULT_WATERMARK",
        "SEEDANCE_MODEL",
        "VOLC_ARK_API_KEY",
    },
    "content-prod-voice-doubao-tts-generation": {
        "VOLC_TTS_API_VERSION",
        "VOLC_TTS_API_KEY",
        "VOLC_TTS_ACCESS_TOKEN",
        "VOLC_TTS_APPID",
        "VOLC_TTS_CLUSTER",
        "VOLC_TTS_RESOURCE_ID",
        "VOLC_TTS_MODEL",
        "VOLC_TTS_VOICE",
        "VOLC_TTS_SPEAKER",
        "VOLC_TTS_EMOTION",
    },
}

RESERVED_ENV_KEYS = set().union(*SKILL_ENV_KEYS.values()) | {
    "COVERR_APP_ID",
    "FREESOUND_CLIENT_ID",
    "OPENVERSE_CLIENT_ID",
    "OPENVERSE_CLIENT_SECRET",
    "ADOBE_STOCK_API_KEY",
    "ADOBE_STOCK_PRODUCT",
    "SHUTTERSTOCK_CLIENT_ID",
    "SHUTTERSTOCK_CLIENT_SECRET",
    "TWITTERAPI_IO_API_KEY",
    "TWITTERAPI_IO_BASE_URL",
    "TIKHUB_API_KEY",
    "TIKHUB_BASE_URL",
    "SCRAPECREATORS_API_KEY",
    "SCRAPE_CREATORS_API_KEY",
    "BRAVE_API_KEY",
    "EXA_API_KEY",
    "SERPER_API_KEY",
    "PARALLEL_API_KEY",
    "APIFY_API_TOKEN",
    "FIRECRAWL_API_KEY",
    "PERPLEXITY_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "XAI_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_GENAI_API_KEY",
    "GROQ_API_KEY",
    "LAST30DAYS_API_KEY",
    "LAST30DAYS_API_BASE",
    "XQUIK_API_KEY",
    "TRUTHSOCIAL_TOKEN",
    "XIAOHONGSHU_API_BASE",
    "VOLC_SPEECH_API_KEY",
    "VOLC_SPEECH_RESOURCE_ID",
    "DASHSCOPE_API_KEY",
    "QWEN_TTS_MODEL",
    "QWEN_TTS_VOICE",
    "VOLC_TTS_SECRET_KEY",
    "VOLC_ARK_ENDPOINT_ID",
    "VOLC_ARK_MODEL",
    "TRIPO_API_KEY",
    "INCLUDE_SOURCES",
    "EXCLUDE_SOURCES",
}
ENV_KEY = re.compile(r"^[A-Z][A-Z0-9_]*$")
MAX_ENV_FILE_BYTES = 256 * 1024

SKILL_TOOLS = {
    "content-asset-video-video-highlight-skill": ("ffmpeg", "ffprobe"),
    "content-asset-x-toolkit": ("yt-dlp", "ffmpeg", "ffprobe"),
    "content-asset-youtube-toolkit": ("yt-dlp", "ffmpeg", "ffprobe"),
    "content-prod-img-html-css-social-card-renderer": ("node", "playwright", "chromium"),
    "content-prod-music-doubao-music-generation": ("ffmpeg", "ffprobe"),
    "content-prod-video-add-robot-presenter-overlay": ("ffmpeg", "ffprobe", "rhubarb"),
    "content-prod-video-create-gamified-tutorial": ("godot", "ffmpeg", "ffprobe"),
    "content-prod-video-compose-remotion-video": ("node", "ffmpeg", "ffprobe"),
    "content-prod-video-create-retro-pixel-explainer": ("ffmpeg", "ffprobe"),
    "content-prod-video-generate-seedance-shot": ("ffmpeg", "ffprobe"),
    "content-prod-video-create-shape-morph-effect": ("ffmpeg", "ffprobe"),
    "content-prod-video-create-whiteboard-explainer": ("ffmpeg", "ffprobe"),
    "content-prod-voice-doubao-tts-generation": ("ffmpeg", "ffprobe"),
}

SKILL_OPTIONAL_TOOLS = {
    "content-prod-video-create-gamified-tutorial": ("blender",),
}

SERVER_EXECUTION_MODES = {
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

SKILL_ASSET_PACKS = {
    "content-prod-video-create-gamified-tutorial": SKILLS_ROOT
    / "content-prod-video-create-gamified-tutorial"
    / "assets"
    / "starter-pack",
    "content-prod-video-create-retro-pixel-explainer": SKILLS_ROOT
    / "content-prod-video-create-retro-pixel-explainer"
    / "assets"
    / "agent-workshop",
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


class RuntimeToolError(RuntimeError):
    """A safe, user-facing failure while managing a locked runtime tool."""


def locked_tool(name: str) -> dict[str, Any]:
    try:
        payload = json.loads(TOOLS_LOCK_PATH.read_text(encoding="utf-8"))
        tool = payload["tools"][name]
        platform_lock = tool["darwin"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise RuntimeToolError(f"Invalid runtime tool lock for {name}") from exc
    required = ("version", "minimum_version", "source")
    platform_required = ("asset", "url", "sha256", "size")
    if not all(isinstance(tool.get(key), str) and tool[key] for key in required):
        raise RuntimeToolError(f"Incomplete runtime tool lock for {name}")
    if not all(platform_lock.get(key) for key in platform_required):
        raise RuntimeToolError(f"Incomplete macOS runtime tool lock for {name}")
    url = str(platform_lock["url"])
    digest = str(platform_lock["sha256"])
    if not url.startswith("https://github.com/yt-dlp/yt-dlp/releases/download/"):
        raise RuntimeToolError(f"Untrusted runtime tool URL for {name}")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise RuntimeToolError(f"Invalid runtime tool digest for {name}")
    return {**tool, "platform": platform_lock}


def runtime_tools_home() -> Path:
    return RUNTIME_HOME / "tools"


def locked_tool_path(name: str) -> Path:
    return runtime_tools_home() / name


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def release_version(value: str) -> tuple[int, int, int] | None:
    match = re.search(r"(?<!\d)(\d{4})\.(\d{1,2})\.(\d{1,2})(?!\d)", value)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def version_meets_minimum(version: str, minimum: str) -> bool:
    parsed = release_version(version)
    required = release_version(minimum)
    return parsed is not None and required is not None and parsed >= required


def executable_version(path: Path, name: str) -> str:
    version_args = {
        "python3": ["--version"],
        "node": ["--version"],
        "npm": ["--version"],
        "ffmpeg": ["-version"],
        "ffprobe": ["-version"],
        "yt-dlp": ["--version"],
        "rhubarb": ["--version"],
        "godot": ["--version"],
        "blender": ["--version"],
    }.get(name, ["--version"])
    try:
        proc = subprocess.run(
            [str(path), *version_args],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    lines = (proc.stdout or proc.stderr).splitlines()
    return redact(lines[0], 240) if proc.returncode == 0 and lines else "unknown"


def install_locked_tool(name: str) -> dict[str, Any]:
    if platform.system() != "Darwin":
        raise RuntimeToolError(f"Locked {name} installation supports macOS only")
    lock = locked_tool(name)
    platform_lock = lock["platform"]
    target = locked_tool_path(name)
    expected_sha = str(platform_lock["sha256"])
    expected_size = int(platform_lock["size"])
    if target.is_file() and os.access(target, os.X_OK):
        if file_sha256(target) == expected_sha:
            version = executable_version(target, name)
            if version_meets_minimum(version, str(lock["minimum_version"])):
                return {"name": name, "path": str(target), "version": version, "installed": False}

    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        str(platform_lock["url"]),
        headers={"User-Agent": f"content-studio/{VERSION}"},
    )
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix=f".{name}-", dir=target.parent, delete=False) as temporary:
            temporary_path = Path(temporary.name)
            digest = hashlib.sha256()
            size = 0
            with urllib.request.urlopen(request, timeout=30) as response:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    temporary.write(chunk)
                    digest.update(chunk)
                    size += len(chunk)
        if size != expected_size or digest.hexdigest() != expected_sha:
            raise RuntimeToolError(f"Downloaded {name} failed size or SHA-256 verification")
        temporary_path.chmod(0o755)
        os.replace(temporary_path, target)
        temporary_path = None
    except (OSError, urllib.error.URLError) as exc:
        raise RuntimeToolError(f"Could not download locked {name}: {redact(str(exc), 400)}") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    version = executable_version(target, name)
    if not version_meets_minimum(version, str(lock["minimum_version"])):
        raise RuntimeToolError(f"Installed {name} did not report the required version")
    return {"name": name, "path": str(target), "version": version, "installed": True}


def parse_env_file(path: Path, *, required: bool = False) -> dict[str, str]:
    if not path.is_file():
        if required:
            raise ValueError(f"Configured env file does not exist: {path}")
        return {}
    if path.stat().st_size > MAX_ENV_FILE_BYTES:
        raise ValueError(f"Env file exceeds {MAX_ENV_FILE_BYTES} bytes: {path}")
    values: dict[str, str] = {}
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            raise ValueError(f"Invalid env line {line_number} in {path}")
        key, value = line.split("=", 1)
        key = key.strip()
        if not ENV_KEY.fullmatch(key):
            raise ValueError(f"Invalid env key on line {line_number} in {path}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def build_skill_env(
    skill: str,
    *,
    base_env: dict[str, str] | None = None,
    config_home: Path = CONFIG_HOME,
    repository_env: Path = REPOSITORY_ENV_FILE,
) -> dict[str, str]:
    base = dict(os.environ if base_env is None else base_env)
    allowed = SKILL_ENV_KEYS.get(skill, set())
    env = dict(base)
    for key in RESERVED_ENV_KEYS - allowed:
        env.pop(key, None)
    if not allowed:
        return env

    candidates: list[tuple[Path, bool]] = [(config_home / ".env", False)]
    provider_file = SKILL_CONFIG_FILES.get(skill)
    if provider_file:
        candidates.append((config_home / provider_file, False))
    candidates.append((repository_env, False))
    explicit = base.get("CONTENT_STUDIO_ENV_FILE", "").strip()
    if explicit:
        candidates.append((Path(explicit).expanduser(), True))

    configured: dict[str, str] = {}
    for path, required in candidates:
        configured.update({key: value for key, value in parse_env_file(path, required=required).items() if key in allowed})
    for key, value in configured.items():
        if key not in base:
            env[key] = value
    return env


def command_version(name: str, *, target: str = "macos") -> dict[str, Any]:
    isolated = locked_tool_path(name) if name == "yt-dlp" else None
    if isolated is not None and isolated.is_file():
        executable = str(isolated)
        source = "isolated"
    else:
        candidates = ("godot", "godot4") if name == "godot" else (name,)
        executable = next((path for candidate in candidates if (path := shutil.which(candidate))), None)
        source = "path" if executable else None
    available = bool(executable and Path(executable).is_file() and os.access(executable, os.X_OK))
    result: dict[str, Any] = {"available": available, "path": executable, "source": source}
    if not executable:
        if name == "yt-dlp":
            lock = locked_tool(name)
            result.update(
                {
                    "minimum_version": lock["minimum_version"],
                    "version_ok": False,
                    "isolated": False,
                    "ready": False,
                }
            )
        return result
    result["version"] = executable_version(Path(executable), name)
    if name == "yt-dlp":
        lock = locked_tool(name)
        result.update(
            {
                "minimum_version": lock["minimum_version"],
                "version_ok": version_meets_minimum(result["version"], str(lock["minimum_version"])),
                "isolated": source == "isolated",
            }
        )
        result["ready"] = bool(
            result["available"]
            and result["version_ok"]
            and (result["isolated"] or target == "multica-server")
        )
    else:
        result["ready"] = result["available"]
    return result


def playwright_status() -> dict[str, Any]:
    local = RUNTIME_HOME / "node_modules" / ".bin" / "playwright"
    path = str(local) if local.is_file() else shutil.which("playwright")
    return {"available": bool(path), "path": path}


def chromium_status() -> dict[str, Any]:
    configured = os.environ.get("CONTENT_STUDIO_CHROMIUM_PATH", "").strip()
    if configured:
        configured_path = Path(configured).expanduser()
        available = configured_path.is_file() and os.access(configured_path, os.X_OK)
        return {
            "available": available,
            "path": str(configured_path),
            "source": "CONTENT_STUDIO_CHROMIUM_PATH",
            "locations": [str(configured_path)] if available else [],
        }
    system = next(
        (
            path
            for name in ("chromium-browser", "chromium", "google-chrome-stable", "google-chrome")
            if (path := shutil.which(name))
        ),
        None,
    )
    if system:
        return {"available": True, "path": system, "source": "path", "locations": [system]}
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
    return {"available": bool(matches), "path": None, "source": "playwright-cache", "locations": matches[:6]}


def font_status() -> dict[str, Any]:
    candidates = [
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        Path("/Library/Fonts/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.otf"),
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


def bundled_asset_status(skill: str, root: Path) -> dict[str, Any]:
    try:
        manifest = load_manifest(root)
        return {**verify(root, manifest), "path": str(root)}
    except AssetPackError as exc:
        return {"ok": False, "path": str(root), "error": str(exc)}


def whiteboard_asset_status() -> dict[str, Any]:
    root = SKILLS_ROOT / "content-prod-video-create-whiteboard-explainer" / "assets"
    manifest_path = root / "hand-marker.json"
    image_path = root / "hand-marker.png"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = manifest["sha256"]
        ok = image_path.is_file() and file_sha256(image_path) == expected
        return {
            "ok": ok,
            "path": str(root),
            "asset_id": manifest.get("asset_id"),
            "width": manifest.get("width"),
            "height": manifest.get("height"),
            "tip": manifest.get("tip"),
            "mirror": manifest.get("mirror"),
            "error": None if ok else "hand-marker.png is missing or failed SHA-256 verification",
        }
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        return {"ok": False, "path": str(root), "error": f"Invalid hand marker manifest: {exc}"}


def doctor(args: argparse.Namespace) -> int:
    if args.skill and not (SKILLS_ROOT / args.skill / "SKILL.md").is_file():
        return emit({"ok": False, "error": f"Unknown skill: {args.skill}"}, error=True)

    tools = {
        name: command_version(name, target=args.target)
        for name in ("python3", "node", "npm", "ffmpeg", "ffprobe", "yt-dlp", "rhubarb", "godot", "blender")
    }
    tools["playwright"] = playwright_status()
    tools["chromium"] = chromium_status()
    execution_mode = SERVER_EXECUTION_MODES.get(args.skill) if args.target == "multica-server" and args.skill else None
    if args.target == "multica-server" and execution_mode in {"native", "render-handoff"}:
        required = {"python3"}
    else:
        required = set(SKILL_TOOLS.get(args.skill, ())) if args.skill else {"python3"}
    optional = set(SKILL_OPTIONAL_TOOLS.get(args.skill, ())) if args.skill else set()
    missing_required = sorted(name for name in required if not tools[name]["available"])
    incompatible_required = sorted(
        name
        for name in required
        if tools[name]["available"] and not tools[name].get("ready", tools[name]["available"])
    )
    output = writable_status(DEFAULT_OUTPUT_ROOT / (args.skill or "doctor"))
    configs = {name: {"path": str(CONFIG_HOME / filename), "exists": (CONFIG_HOME / filename).is_file()} for name, filename in CONFIG_FILES.items()}
    assets = {skill: bundled_asset_status(skill, root) for skill, root in SKILL_ASSET_PACKS.items()}
    assets["content-prod-video-create-whiteboard-explainer"] = whiteboard_asset_status()
    selected_assets = {args.skill: assets[args.skill]} if args.skill in assets else (assets if args.skill is None else {})
    assets_ok = all(status["ok"] for status in selected_assets.values())
    payload = {
        "ok": not missing_required
        and not incompatible_required
        and assets_ok
        and output["writable"]
        and (platform.system() == "Darwin" if args.target == "macos" else platform.system() == "Linux"),
        "plugin_version": VERSION,
        "target": args.target,
        "execution_mode": execution_mode,
        "platform": platform.platform(),
        "skill": args.skill,
        "runtime": {"path": str(RUNTIME_HOME), "exists": RUNTIME_HOME.is_dir()},
        "tools": tools,
        "font": font_status(),
        "config": configs,
        "output": output,
        "required_tools": sorted(required),
        "optional_tools": sorted(optional),
        "missing_required": missing_required,
        "incompatible_required": incompatible_required,
        "assets": selected_assets,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Content Studio {VERSION} doctor: {'ready' if payload['ok'] else 'attention required'}")
        for name, status in tools.items():
            ready = status.get("ready", status["available"])
            print(f"- {name}: {'ok' if ready else ('incompatible' if status['available'] else 'missing')}")
        if missing_required:
            print(f"Missing for selected scope: {', '.join(missing_required)}")
        if incompatible_required:
            print(f"Incompatible for selected scope: {', '.join(incompatible_required)}")
        for skill, status in selected_assets.items():
            print(f"- assets {skill}: {'ok' if status['ok'] else 'invalid'}")
    return 0


def setup_tool_plan(profile: str) -> list[dict[str, Any]]:
    if profile not in {"media", "all"}:
        return []
    lock = locked_tool("yt-dlp")
    platform_lock = lock["platform"]
    return [
        {
            "name": "yt-dlp",
            "version": lock["version"],
            "minimum_version": lock["minimum_version"],
            "asset": platform_lock["asset"],
            "sha256": platform_lock["sha256"],
            "destination": str(locked_tool_path("yt-dlp")),
        }
    ]


def setup_commands(profile: str) -> list[list[str]]:
    python = RUNTIME_HOME / "python" / "bin" / "python"
    bootstrap_python = (shutil.which("python3.11") if profile == "server" else sys.executable) or sys.executable
    commands = [
        [bootstrap_python, "-m", "venv", str(RUNTIME_HOME / "python")],
        [str(python), "-m", "pip", "install", "--disable-pip-version-check", "--requirement", str(RUNTIME_SOURCE / "requirements-minimal.lock")],
    ]
    if profile in {"media", "all"}:
        commands.append([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--requirement", str(RUNTIME_SOURCE / "requirements-media.lock")])
    if profile in {"media", "all", "server"}:
        commands.append(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--prefix", str(RUNTIME_HOME)])
        if profile != "server":
            commands.append([str(RUNTIME_HOME / "node_modules" / ".bin" / "playwright"), "install", "chromium"])
    return commands


def setup(args: argparse.Namespace) -> int:
    commands = setup_commands(args.profile)
    tool_plan = setup_tool_plan(args.profile)
    state_path = RUNTIME_HOME / "setup-state.json"
    if args.dry_run:
        return emit(
            {
                "ok": True,
                "dry_run": True,
                "profile": args.profile,
                "runtime": str(RUNTIME_HOME),
                "commands": commands,
                "locked_tools": tool_plan,
            }
        )

    if args.profile != "server" and platform.system() != "Darwin":
        return emit({"ok": False, "error": f"Content Studio {VERSION} setup supports macOS only"}, error=True)
    if args.profile == "server" and platform.system() != "Linux":
        return emit({"ok": False, "error": f"Content Studio {VERSION} server setup supports Linux only"}, error=True)
    if shutil.which("python3") is None:
        return emit({"ok": False, "error": "python3 is required on PATH"}, error=True)
    if args.profile in {"media", "all", "server"} and shutil.which("npm") is None:
        return emit({"ok": False, "error": "npm is required on PATH for media/all/server"}, error=True)

    expected = {
        "version": VERSION,
        "profile": args.profile,
        "locked_tools": {item["name"]: item["version"] for item in tool_plan},
    }
    if state_path.is_file():
        try:
            current = json.loads(state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            current = {}
        python_ready = (RUNTIME_HOME / "python" / "bin" / "python").is_file()
        media_ready = (RUNTIME_HOME / "node_modules" / ".bin" / "playwright").is_file()
        yt_dlp_ready = command_version(
            "yt-dlp", target="multica-server" if args.profile == "server" else "macos"
        ).get("ready") is True
        runtime_ready = args.profile == "minimal" or (
            media_ready and (chromium_status()["available"] if args.profile == "server" else yt_dlp_ready)
        )
        if current == expected and python_ready and runtime_ready:
            return emit(
                {
                    "ok": True,
                    "profile": args.profile,
                    "runtime": str(RUNTIME_HOME),
                    "already_ready": True,
                    "tools": [command_version(item["name"]) for item in tool_plan],
                }
            )

    RUNTIME_HOME.mkdir(parents=True, exist_ok=True)
    shutil.copy2(RUNTIME_SOURCE / "package.json", RUNTIME_HOME / "package.json")
    shutil.copy2(RUNTIME_SOURCE / "package-lock.json", RUNTIME_HOME / "package-lock.json")
    env = os.environ.copy()
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(RUNTIME_HOME / "browsers")
    if args.profile == "server":
        env["PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD"] = "1"
    completed: list[list[str]] = []
    installed_tools: list[dict[str, Any]] = []
    try:
        for command in commands:
            subprocess.run(command, check=True, env=env)
            completed.append(command)
        for item in tool_plan:
            installed_tools.append(install_locked_tool(item["name"]))
    except (OSError, subprocess.CalledProcessError, RuntimeToolError) as exc:
        return emit({"ok": False, "error": redact(str(exc)), "completed_steps": len(completed)}, error=True)
    state_path.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return emit(
        {
            "ok": True,
            "profile": args.profile,
            "runtime": str(RUNTIME_HOME),
            "already_ready": False,
            "tools": installed_tools,
        }
    )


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
    try:
        env = build_skill_env(args.skill)
    except (OSError, UnicodeError, ValueError) as exc:
        return emit({"ok": False, "error": redact(str(exc))}, error=True)
    env["CONTENT_STUDIO_OUTPUT_DIR"] = str(output_dir)
    env["CONTENT_STUDIO_CONFIG_HOME"] = str(CONFIG_HOME)
    env["CONTENT_STUDIO_RUNTIME_HOME"] = str(RUNTIME_HOME)
    if os.environ.get("CONTENT_STUDIO_CHROMIUM_PATH"):
        env["CONTENT_STUDIO_CHROMIUM_PATH"] = os.environ["CONTENT_STUDIO_CHROMIUM_PATH"]
    env["PLAYWRIGHT_BROWSERS_PATH"] = str(RUNTIME_HOME / "browsers")
    existing_path = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(part for part in (str(runtime_tools_home()), existing_path) if part)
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


def run_tool(args: argparse.Namespace) -> int:
    status = command_version(args.tool)
    if not status.get("ready") or not status.get("isolated"):
        return emit(
            {
                "ok": False,
                "error": f"Isolated {args.tool} is missing or incompatible; run content-studio setup --profile media",
                "tool": status,
            },
            error=True,
        )
    tool_args = list(args.tool_args)
    if tool_args[:1] == ["--"]:
        tool_args = tool_args[1:]
    env = os.environ.copy()
    existing_path = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(part for part in (str(runtime_tools_home()), existing_path) if part)
    try:
        proc = subprocess.run([str(locked_tool_path(args.tool)), *tool_args], env=env, check=False)
    except OSError as exc:
        return emit({"ok": False, "error": redact(str(exc)), "tool": args.tool}, error=True)
    return proc.returncode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="content-studio")
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor_parser = subparsers.add_parser("doctor", help="Read-only dependency and configuration checks")
    doctor_parser.add_argument("--json", action="store_true")
    doctor_parser.add_argument("--skill")
    doctor_parser.add_argument("--target", choices=("macos", "multica-server"), default="macos")
    doctor_parser.set_defaults(func=doctor)

    setup_parser = subparsers.add_parser("setup", help="Install the isolated, versioned runtime")
    setup_parser.add_argument("--profile", choices=("minimal", "media", "all", "server"), required=True)
    setup_parser.add_argument("--dry-run", action="store_true")
    setup_parser.set_defaults(func=setup)

    run_parser = subparsers.add_parser("run", help="Run a bundled Skill script through the isolated runtime")
    run_parser.add_argument("--output-dir")
    run_parser.add_argument("skill")
    run_parser.add_argument("script")
    run_parser.add_argument("script_args", nargs=argparse.REMAINDER)
    run_parser.set_defaults(func=run_script)

    tool_parser = subparsers.add_parser("tool", help="Run a locked executable from the isolated runtime")
    tool_parser.add_argument("tool", choices=("yt-dlp",))
    tool_parser.add_argument("tool_args", nargs=argparse.REMAINDER)
    tool_parser.set_defaults(func=run_tool)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
