#!/usr/bin/env python3
"""Offline and dry-run smoke tests for the public plugin."""

from __future__ import annotations

import importlib.util
import json
import os
import py_compile
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "content-studio"
SKILLS = PLUGIN / "skills"
CLI = PLUGIN / "bin" / "content-studio"

EXPECTED_EXAMPLE_KEYS = {
    "PEXELS_API_KEY",
    "PIXABAY_API_KEY",
    "COVERR_API_KEY",
    "COVERR_APP_ID",
    "UNSPLASH_ACCESS_KEY",
    "FREESOUND_API_KEY",
    "FREESOUND_CLIENT_ID",
    "FREESOUND_OAUTH_TOKEN",
    "GIPHY_API_KEY",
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
    "INCLUDE_SOURCES",
    "EXCLUDE_SOURCES",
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
    "VOLCENGINE_ACCESS_KEY_ID",
    "VOLCENGINE_SECRET_ACCESS_KEY",
    "VOLC_ARK_API_KEY",
    "VOLC_ARK_ENDPOINT_ID",
    "VOLC_ARK_MODEL",
    "TRIPO_API_KEY",
}

SENSITIVE_KEY_MARKERS = ("API_KEY", "TOKEN", "SECRET", "PASSWORD", "ACCESS_KEY", "CLIENT_ID", "APPID", "APP_ID")
CONFIG_ANNOTATION_MARKERS = ("[已使用", "[兼容预留", "[暂未接入", "[兼容别名")


def run(command: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=env, check=False)
    if process.returncode != 0:
        raise RuntimeError(
            f"command failed ({process.returncode}): {' '.join(command)}\n"
            f"stdout={process.stdout[-2000:]}\nstderr={process.stderr[-2000:]}"
        )
    return process


def syntax_checks() -> int:
    count = 0
    for path in ROOT.rglob("*.json"):
        if ".git" not in path.parts:
            text = path.read_text(encoding="utf-8")
            if "{{" in text and "}}" in text:
                continue
            json.loads(text)
            count += 1
    for path in PLUGIN.rglob("*.py"):
        py_compile.compile(str(path), doraise=True)
        count += 1
    for path in PLUGIN.rglob("*.sh"):
        run(["bash", "-n", str(path)])
        count += 1
    if os.environ.get("CONTENT_STUDIO_SKIP_NODE") != "1":
        for path in PLUGIN.rglob("*.mjs"):
            run(["node", "--check", str(path)])
            count += 1
        for path in PLUGIN.rglob("*.js"):
            run(["node", "--check", str(path)])
            count += 1
    return count


def help_checks() -> int:
    count = 0
    for path in sorted(PLUGIN.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "ArgumentParser" not in text or "import bpy" in text:
            continue
        run([sys.executable, str(path), "--help"])
        count += 1
    run([str(CLI), "--help"])
    return count + 1


def configuration_contract() -> int:
    values: dict[str, str] = {}
    annotations: dict[str, str] = {}
    lines = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
    for index, raw_line in enumerate(lines):
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        values[key] = value.strip()
        annotations[key] = lines[index - 1].strip() if index else ""
    missing = sorted(EXPECTED_EXAMPLE_KEYS - values.keys())
    if missing:
        raise RuntimeError(f".env.example is missing provider keys: {missing}")
    nonempty_secrets = sorted(
        key for key, value in values.items()
        if value and any(marker in key for marker in SENSITIVE_KEY_MARKERS)
    )
    if nonempty_secrets:
        raise RuntimeError(f".env.example contains non-empty provider secrets: {nonempty_secrets}")
    incomplete_annotations = sorted(
        key for key, annotation in annotations.items()
        if not annotation.startswith("# ")
        or not any(marker in annotation for marker in CONFIG_ANNOTATION_MARKERS)
        or "Skill：" not in annotation
    )
    if incomplete_annotations:
        raise RuntimeError(
            ".env.example variables need a Chinese status, purpose, and Skill annotation: "
            f"{incomplete_annotations}"
        )
    return 1


def shared_env_contract(temp: Path) -> int:
    runner_path = PLUGIN / "scripts" / "content_studio.py"
    spec = importlib.util.spec_from_file_location("content_studio_runner_test", runner_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load the Content Studio runner")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)

    example_keys = {
        line.split("=", 1)[0].strip()
        for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#") and "=" in line
    }
    unreserved = sorted(example_keys - runner.RESERVED_ENV_KEYS)
    if unreserved:
        raise RuntimeError(f"shared runner does not classify .env.example keys: {unreserved}")

    config_home = temp / "config"
    config_home.mkdir()
    repository_env = temp / "repository.env"
    explicit_env = temp / "explicit.env"
    (config_home / ".env").write_text(
        "PEXELS_API_KEY=global-media\nVOLC_TTS_API_KEY=global-tts\n",
        encoding="utf-8",
    )
    (config_home / "media-assets.env").write_text("PEXELS_API_KEY=provider-media\n", encoding="utf-8")
    repository_env.write_text("PEXELS_API_KEY=repository-media\nARK_API_KEY=repository-ark\n", encoding="utf-8")
    explicit_env.write_text("PEXELS_API_KEY=explicit-media\nVOLC_TTS_API_KEY=explicit-tts\n", encoding="utf-8")

    media_env = runner.build_skill_env(
        "content-asset-search-media-assets",
        base_env={"PATH": "/usr/bin", "PEXELS_API_KEY": "process-media", "CONTENT_STUDIO_ENV_FILE": str(explicit_env)},
        config_home=config_home,
        repository_env=repository_env,
    )
    if media_env.get("PEXELS_API_KEY") != "process-media" or "VOLC_TTS_API_KEY" in media_env:
        raise RuntimeError("shared env precedence or media Skill isolation failed")

    tts_env = runner.build_skill_env(
        "content-prod-voice-doubao-tts-generation",
        base_env={
            "PATH": "/usr/bin",
            "PEXELS_API_KEY": "must-not-leak",
            "TWITTERAPI_IO_API_KEY": "compatibility-key-must-not-leak",
            "CONTENT_STUDIO_ENV_FILE": str(explicit_env),
        },
        config_home=config_home,
        repository_env=repository_env,
    )
    if (
        tts_env.get("VOLC_TTS_API_KEY") != "explicit-tts"
        or "PEXELS_API_KEY" in tts_env
        or "TWITTERAPI_IO_API_KEY" in tts_env
    ):
        raise RuntimeError("shared env explicit-file precedence or TTS Skill isolation failed")
    return 1


def env_migration_contract(temp: Path) -> int:
    destination = temp / "content-studio.env"
    source_one = temp / "source-one.env"
    source_two = temp / "source-two.env"
    destination.write_text(
        "# destination\nPEXELS_API_KEY=\nVOLC_TTS_API_KEY=keep-existing\nFIRECRAWL_API_KEY=\n",
        encoding="utf-8",
    )
    source_one.write_text(
        "PEXELS_API_KEY=source-media-placeholder\nVOLC_TTS_API_KEY=must-not-overwrite\nUNDECLARED_KEY=must-not-copy\n",
        encoding="utf-8",
    )
    source_two.write_text("FIRECRAWL_API_KEY=source-crawler-placeholder\n", encoding="utf-8")
    process = run(
        [
            sys.executable,
            str(ROOT / "scripts" / "migrate_env_values.py"),
            "--destination",
            str(destination),
            "--source",
            str(source_one),
            "--source",
            str(source_two),
        ]
    )
    migrated = destination.read_text(encoding="utf-8")
    if "PEXELS_API_KEY=source-media-placeholder" not in migrated:
        raise RuntimeError("env migration did not fill a blank declared key")
    if "VOLC_TTS_API_KEY=keep-existing" not in migrated or "must-not-overwrite" in migrated:
        raise RuntimeError("env migration overwrote a non-empty destination value")
    if "UNDECLARED_KEY" in migrated:
        raise RuntimeError("env migration copied an undeclared key")
    if "source-media-placeholder" in process.stdout or "source-crawler-placeholder" in process.stdout:
        raise RuntimeError("env migration printed a value")
    if destination.stat().st_mode & 0o077:
        raise RuntimeError("env migration did not enforce mode 600")
    return 1


def dry_runs(temp: Path) -> int:
    tts = SKILLS / "content-prod-voice-doubao-tts-generation" / "scripts"
    music = SKILLS / "content-prod-music-doubao-music-generation" / "scripts" / "volcengine-ai-music.py"
    seedance = SKILLS / "content-prod-video-seedance-video-generation" / "scripts" / "seedance-task.py"
    seed3d = SKILLS / "content-prod-model3d-seed3d-model-generation" / "scripts" / "seed3d_generate.py"
    prompt = temp / "prompt.md"
    prompt.write_text("## Prompt\nA paper boat crosses a calm blue surface. No text.\n", encoding="utf-8")

    commands = [
        ([sys.executable, str(tts / "synthesize-volcengine-tts.py"), "--text", "测试", "--output", str(temp / "tts.wav"), "--dry-run"], True),
        ([sys.executable, str(tts / "synthesize-volcengine-tts-ws.py"), "--text", "测试", "--output", str(temp / "tts-ws.mp3"), "--dry-run"], True),
        ([sys.executable, str(music), "--dry-run", "create-bgm", "--text", "calm instrumental"], True),
        ([sys.executable, str(seedance), "--prompt-file", str(prompt), "--output-dir", str(temp / "seedance"), "--dry-run"], True),
        ([sys.executable, str(seed3d), "https://example.com/input.png", "--output-dir", str(temp / "seed3d"), "--dry-run"], True),
        ([str(CLI), "doctor", "--json"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-prod-img-social-card-maker"], False),
        ([str(CLI), "setup", "--profile", "minimal", "--dry-run"], True),
        ([str(CLI), "setup", "--profile", "media", "--dry-run"], True),
    ]
    for command, require_ready in commands:
        result = run(command)
        payload = json.loads(result.stdout)
        if not isinstance(payload, dict) or not isinstance(payload.get("ok"), bool):
            raise RuntimeError(f"dry-run did not return status JSON: {' '.join(command)}")
        if require_ready and payload["ok"] is not True:
            raise RuntimeError(f"dry-run did not return ready JSON: {' '.join(command)}")
    return len(commands)


def artifact_checks(temp: Path) -> int:
    blog = SKILLS / "content-prod-blog-content-creator"
    article = temp / "blog" / "article.md"
    run(
        [
            sys.executable,
            str(blog / "scripts" / "init_article.py"),
            "--title",
            "A verifiable content workflow",
            "--kind",
            "analysis",
            "--output",
            str(article),
        ]
    )
    if not article.is_file() or "## 来源" not in article.read_text(encoding="utf-8"):
        raise RuntimeError("blog initializer did not create a source-aware article scaffold")

    highlight = SKILLS / "content-asset-video-video-highlight-skill"
    plan = highlight / "assets" / "sample_clip_plan.json"
    clips = temp / "clips"
    clips.mkdir()
    page = temp / "highlight" / "index.html"
    page.parent.mkdir()
    run([sys.executable, str(highlight / "scripts" / "video_highlight.py"), "validate-plan", str(plan)])
    run([sys.executable, str(highlight / "scripts" / "video_highlight.py"), "page", "--plan", str(plan), "--clips-dir", str(clips), "--output", str(page)])
    if not page.is_file():
        raise RuntimeError("highlight page was not created")

    remotion = SKILLS / "content-prod-video-remotion-lottie-video"
    remotion_output = temp / "remotion"
    run(["bash", str(remotion / "scripts" / "init_project.sh"), str(remotion_output)])
    if not (remotion_output / "package-lock.json").is_file():
        raise RuntimeError("Remotion initializer did not copy the lockfile")

    short_video = SKILLS / "content-prod-video-high-quality-ai-short-video"
    short_output = temp / "short-video"
    run([sys.executable, str(short_video / "scripts" / "init_ai_short_video.py"), str(short_output)])
    if not (short_output / "production.json").is_file():
        raise RuntimeError("short-video initializer did not create production.json")
    return 4


def main() -> int:
    checks = syntax_checks() + help_checks() + configuration_contract()
    with tempfile.TemporaryDirectory(prefix="content-studio-smoke-") as temp_dir:
        temp = Path(temp_dir)
        checks += shared_env_contract(temp)
        checks += env_migration_contract(temp)
        checks += dry_runs(temp)
        checks += artifact_checks(temp)
    print(json.dumps({"ok": True, "checks": checks}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
