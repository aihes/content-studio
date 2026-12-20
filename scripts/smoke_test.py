#!/usr/bin/env python3
"""Offline and dry-run smoke tests for the public plugin."""

from __future__ import annotations

import importlib.util
import json
import os
import py_compile
import shutil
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
    "CLOUDFLARE_ACCOUNT_ID",
    "CLOUDFLARE_API_TOKEN",
    "BROWSER_KITESURF_SKILL_DIR",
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
    (config_home / "social-research.env").write_text(
        "TWITTERAPI_IO_API_KEY=provider-x\n"
        "CLOUDFLARE_ACCOUNT_ID=provider-cloudflare-account\n"
        "CLOUDFLARE_API_TOKEN=provider-cloudflare-token\n"
        "TIKHUB_API_KEY=provider-tikhub\n",
        encoding="utf-8",
    )
    repository_env.write_text("PEXELS_API_KEY=repository-media\nARK_API_KEY=repository-ark\n", encoding="utf-8")
    explicit_env.write_text("PEXELS_API_KEY=explicit-media\nVOLC_TTS_API_KEY=explicit-tts\n", encoding="utf-8")

    media_env = runner.build_skill_env(
        "content-asset-licensed-media-finder",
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

    x_env = runner.build_skill_env(
        "content-asset-x-toolkit",
        base_env={
            "PATH": "/usr/bin",
            "TWITTERAPI_IO_API_KEY": "process-x",
            "TIKHUB_API_KEY": "must-not-leak",
            "PEXELS_API_KEY": "must-not-leak",
        },
        config_home=config_home,
        repository_env=repository_env,
    )
    if (
        x_env.get("TWITTERAPI_IO_API_KEY") != "process-x"
        or x_env.get("CLOUDFLARE_ACCOUNT_ID") != "provider-cloudflare-account"
        or x_env.get("CLOUDFLARE_API_TOKEN") != "provider-cloudflare-token"
        or "TIKHUB_API_KEY" in x_env
        or "PEXELS_API_KEY" in x_env
    ):
        raise RuntimeError("X Toolkit env isolation failed")

    social_env = runner.build_skill_env(
        "content-idea-china-social-radar",
        base_env={
            "PATH": "/usr/bin",
            "TIKHUB_API_KEY": "process-social",
            "PEXELS_API_KEY": "must-not-leak",
            "LARK_CLI_PROFILE": "must-not-leak",
        },
        config_home=config_home,
        repository_env=repository_env,
    )
    if (
        social_env.get("TIKHUB_API_KEY") != "process-social"
        or "PEXELS_API_KEY" in social_env
        or "LARK_CLI_PROFILE" in social_env
    ):
        raise RuntimeError("China Social Radar env isolation failed")

    news_env = runner.build_skill_env(
        "content-idea-ai-news-radar",
        base_env={"PATH": "/usr/bin", "LARK_CLI_PROFILE": "news-profile", "TIKHUB_API_KEY": "must-not-leak"},
        config_home=config_home,
        repository_env=repository_env,
    )
    if news_env.get("LARK_CLI_PROFILE") != "news-profile" or "TIKHUB_API_KEY" in news_env:
        raise RuntimeError("AI News Radar env isolation failed")
    return 1


def runtime_tool_contract(temp: Path) -> int:
    runner_path = PLUGIN / "scripts" / "content_studio.py"
    spec = importlib.util.spec_from_file_location("content_studio_runtime_tool_test", runner_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load the Content Studio runner")
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    runner.RUNTIME_HOME = temp / "runtime-tool"

    lock = runner.locked_tool("yt-dlp")
    if (
        lock.get("version") != "2026.07.04"
        or lock.get("minimum_version") != "2026.07.04"
        or len(str(lock.get("platform", {}).get("sha256", ""))) != 64
    ):
        raise RuntimeError("yt-dlp runtime lock is incomplete")
    if runner.version_meets_minimum("2026.07.04", "2026.07.04") is not True:
        raise RuntimeError("yt-dlp minimum-version equality failed")
    if runner.version_meets_minimum("2025.10.14", "2026.07.04") is not False:
        raise RuntimeError("old yt-dlp version was accepted")

    executable = runner.locked_tool_path("yt-dlp")
    executable.parent.mkdir(parents=True)
    executable.write_text("#!/bin/sh\necho 2026.07.04\n", encoding="utf-8")
    executable.chmod(0o755)
    ready = runner.command_version("yt-dlp")
    if not ready.get("ready") or not ready.get("isolated") or ready.get("source") != "isolated":
        raise RuntimeError("isolated yt-dlp was not preferred or accepted")

    executable.write_text("#!/bin/sh\necho 2025.10.14\n", encoding="utf-8")
    incompatible = runner.command_version("yt-dlp")
    if incompatible.get("ready") or incompatible.get("version_ok"):
        raise RuntimeError("Doctor contract accepted an outdated isolated yt-dlp")
    if runner.SKILL_TOOLS.get("content-asset-x-toolkit") != ("yt-dlp", "ffmpeg", "ffprobe"):
        raise RuntimeError("X Toolkit Doctor dependencies do not match its media runtime")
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


def china_social_contract() -> int:
    script = SKILLS / "content-idea-china-social-radar" / "scripts" / "search_china_social.py"
    spec = importlib.util.spec_from_file_location("china_social_radar_test", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load China Social Radar")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    item = module.normalize_item(
        "xiaohongshu",
        {
            "id": "note-1",
            "note_card": {
                "display_title": "公开笔记",
                "time": 0,
                "user": {"nickname": "作者"},
                "interact_info": {"liked_count": "12"},
            },
        },
    )
    if not item or item["title"] != "公开笔记" or item["published_at"] != "" or item["metrics"].get("likes") != 12:
        raise RuntimeError("China Social Radar normalization contract failed")
    if module.public_url("https://example.com/post?token=secret#fragment") != "https://example.com/post":
        raise RuntimeError("China Social Radar signed-URL stripping failed")
    return 1


def x_public_contract() -> int:
    script = SKILLS / "content-asset-x-toolkit" / "scripts" / "x_public_fetch.py"
    spec = importlib.util.spec_from_file_location("x_public_fetch_test", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load X public fetcher")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    url, tweet_id = module.require_public_x_url("https://x.com/example/status/123456?token=secret#fragment")
    if url != "https://x.com/example/status/123456" or tweet_id != "123456":
        raise RuntimeError("X public URL normalization failed")

    from io import BytesIO
    from unittest.mock import patch

    # Never replace yt-dlp text with a different post from a partial batch.
    with patch.object(module.urllib.request, "build_opener") as opener:
        lookup = opener.return_value.open
        lookup.return_value = BytesIO(b'{"tweets":[{"id":"999","text":"other"}]}')
        options = {"api_key": "test", "base_url": "https://data.example/v1", "timeout": 10}
        try:
            module.fetch_twitterapi(tweet_id, url, **options)
        except module.FetchFailure as exc:
            if str(exc) != "twitterapi-empty-result":
                raise
        else:
            raise RuntimeError("Unexpected fallback to an unrelated tweet")
        if lookup.call_count != 1 or lookup.call_args.args[0].full_url != (
            "https://data.example/v1/twitter/tweets?tweet_ids=123456"
        ):
            raise RuntimeError("Custom single-post endpoint was not respected")
        handler = opener.call_args.args[0]
        if handler.redirect_request(lookup.call_args.args[0], None, 302, "", {}, "https://other.example") is not None:
            raise RuntimeError("Single-post lookup followed a redirect")
        lookup.return_value = BytesIO(b'{"tweets":[{"id":"123456","text":"correct"}]}')
        if module.fetch_twitterapi(tweet_id, url, **options)["content"]["text"] != "correct":
            raise RuntimeError("Requested tweet was not normalized")

    with (
        patch.dict(os.environ, {"TWITTERAPI_IO_API_KEY": "test", "TWITTERAPI_IO_BASE_URL": module.DEFAULT_TWITTERAPI_BASE}),
        patch.object(sys, "argv", [str(script), url, "--no-kitesurf"]),
        patch.object(module, "fetch_ytdlp", return_value={"content": {"text": "kept"}}),
        patch.object(module, "fetch_twitterapi", side_effect=module.FetchFailure("twitterapi-http-410")),
        patch.object(module, "emit") as emit,
    ):
        module.main()
        payload = emit.call_args.args[0]
        if payload["content"]["text"] != "kept" or "--no-twitterapi" not in payload["attempts"][1]["hint"]:
            raise RuntimeError("Discontinued lookup lost prior text or migration guidance")

    normalized = module.normalize_twitterapi(
        {
            "id": "123456",
            "url": "https://x.com/example/status/123456?tracking=1",
            "text": "Public post text",
            "createdAt": "2026-08-08T00:00:00Z",
            "lang": "en",
            "likeCount": "12",
            "viewCount": 34,
            "author": {"name": "Example", "userName": "example"},
        },
        url,
    )
    content = normalized["content"]
    if (
        content["text"] != "Public post text"
        or content["author"]["handle"] != "example"
        or content["metrics"]["likes"] != 12
        or "?" in content["url"]
    ):
        raise RuntimeError("TwitterAPI.io normalization failed")

    rendered = module.normalize_kitesurf(
        {
            "success": True,
            "result": (
                '<html><head><title>Example (@example) on X: "Hello"</title>'
                '<meta property="og:description" content="Fallback description"></head>'
                '<body><article><div data-testid="tweetText">Rendered public text</div>'
                '<time datetime="2026-08-08T00:00:00Z"></time></article></body></html>'
            ),
        },
        url,
    )
    if (
        "Rendered public text" not in rendered["content"]["text"]
        or rendered["content"]["author"]["handle"] != "example"
        or rendered["content"]["published_at"] != "2026-08-08T00:00:00Z"
    ):
        raise RuntimeError("Kitesurf normalization failed")

    title_fallback = module.normalize_kitesurf(
        {
            "success": True,
            "result": (
                '<html><head><title>OpenAI Developers on X: "Main post only" / X</title></head>'
                '<body><article>OpenAI Developers @OpenAIDevs Main post only Reply Author @reply Reply text</article></body></html>'
            ),
        },
        url,
    )
    if (
        title_fallback["content"]["text"] != "Main post only"
        or title_fallback["content"]["author"]["name"] != "OpenAI Developers"
        or title_fallback["content"]["author"]["handle"] != "OpenAIDevs"
    ):
        raise RuntimeError("Kitesurf public-title fallback failed")
    return 1


def dry_runs(temp: Path) -> int:
    tts = SKILLS / "content-prod-voice-doubao-tts-generation" / "scripts"
    music = SKILLS / "content-prod-music-doubao-music-generation" / "scripts" / "volcengine-ai-music.py"
    seedance = SKILLS / "content-prod-video-generate-seedance-shot" / "scripts" / "seedance-task.py"
    seed3d = SKILLS / "content-prod-model3d-seed3d-model-generation" / "scripts" / "seed3d_generate.py"
    china_social = SKILLS / "content-idea-china-social-radar" / "scripts" / "search_china_social.py"
    x_public = SKILLS / "content-asset-x-toolkit" / "scripts" / "x_public_fetch.py"
    prompt = temp / "prompt.md"
    prompt.write_text("## Prompt\nA paper boat crosses a calm blue surface. No text.\n", encoding="utf-8")

    commands = [
        ([sys.executable, str(tts / "synthesize-volcengine-tts.py"), "--text", "测试", "--output", str(temp / "tts.wav"), "--dry-run"], True),
        ([sys.executable, str(tts / "synthesize-volcengine-tts-ws.py"), "--text", "测试", "--output", str(temp / "tts-ws.mp3"), "--dry-run"], True),
        ([sys.executable, str(music), "--dry-run", "create-bgm", "--text", "calm instrumental"], True),
        ([sys.executable, str(seedance), "--prompt-file", str(prompt), "--output-dir", str(temp / "seedance"), "--dry-run"], True),
        ([sys.executable, str(seed3d), "https://example.com/input.png", "--output-dir", str(temp / "seed3d"), "--dry-run"], True),
        ([sys.executable, str(china_social), "--platform", "xiaohongshu", "--query", "AI Agent", "--window", "day", "--sort", "latest", "--dry-run"], True),
        ([sys.executable, str(x_public), "https://x.com/example/status/123456", "--dry-run"], True),
        ([str(CLI), "doctor", "--json"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-prod-img-html-css-social-card-renderer"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-asset-x-toolkit"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-asset-youtube-toolkit"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-prod-video-create-gamified-tutorial"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-prod-video-create-retro-pixel-explainer"], False),
        ([str(CLI), "doctor", "--json", "--skill", "content-prod-video-create-whiteboard-explainer"], False),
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
        if command[-3:] == ["--profile", "media", "--dry-run"]:
            locked_tools = payload.get("locked_tools")
            if not isinstance(locked_tools, list) or not locked_tools or locked_tools[0].get("version") != "2026.07.04":
                raise RuntimeError("media setup dry-run omitted the locked yt-dlp plan")
    return len(commands)


def bundled_asset_contract(temp: Path) -> int:
    gamified = SKILLS / "content-prod-video-create-gamified-tutorial"
    pixel = SKILLS / "content-prod-video-create-retro-pixel-explainer"
    whiteboard = SKILLS / "content-prod-video-create-whiteboard-explainer"
    checks = 0

    for skill, expected_pack, expected_license in (
        (gamified, "content-studio-gamified-starter-v1", "CC0-1.0"),
        (pixel, "content-studio-agent-workshop-pixel-v1", "MIT"),
    ):
        payload = json.loads(run([sys.executable, str(skill / "scripts/manage_assets.py"), "verify"]).stdout)
        if (
            payload.get("ok") is not True
            or payload.get("pack_id") != expected_pack
            or payload.get("license") != expected_license
            or payload.get("redistribution_allowed") is not True
            or payload.get("file_count", 0) < 30
        ):
            raise RuntimeError(f"bundled asset verification failed for {skill.name}")
        checks += 1

    gamified_root = temp / "gamified"
    gamified_command = [
        sys.executable,
        str(gamified / "scripts/init_project.py"),
        "Evidence Crystal",
        "--slug",
        "starter",
        "--platform",
        "shorts",
        "--aspect",
        "16:9",
        "--duration",
        "3",
        "--language",
        "zh",
        "--audience",
        "creators",
        "--learning-goal",
        "understand research to delivery",
        "--output-root",
        str(gamified_root),
    ]
    first = json.loads(run(gamified_command).stdout)
    project = gamified_root / "starter"
    outline = project / "preproduction/content-outline.md"
    outline.write_text("user-authored outline\n", encoding="utf-8")
    second = json.loads(run(gamified_command).stdout)
    manifest = json.loads((project / "asset-manifest.json").read_text(encoding="utf-8"))
    if (
        first.get("reused_project") is not False
        or second.get("reused_project") is not True
        or second.get("asset_pack", {}).get("copied") != 0
        or outline.read_text(encoding="utf-8") != "user-authored outline\n"
        or not manifest.get("assets")
        or not (project / "project.godot").is_file()
    ):
        raise RuntimeError("gamified bundled initializer is not safe and idempotent")
    checks += 1

    pixel_project = temp / "pixel"
    pixel_command = [
        sys.executable,
        str(pixel / "scripts/init_pixel_video.py"),
        str(pixel_project),
        "--topic",
        "Agent Workshop",
        "--learning-goal",
        "understand research create verify",
        "--aspect",
        "16:9",
    ]
    json.loads(run(pixel_command).stdout)
    pixel_second = json.loads(run(pixel_command).stdout)
    if pixel_second.get("asset_pack", {}).get("copied") != 0:
        raise RuntimeError("pixel bundled initializer is not idempotent")
    staged = pixel_project / "public/pixel-assets"
    run(
        [
            sys.executable,
            str(pixel / "scripts/validate_sprite.py"),
            "--asset-id",
            "agent-robot-walk-upright-v4",
            "--asset-library",
            str(staged),
        ]
    )
    preview = pixel_project / "qa/pixel-assets.html"
    run(
        [
            sys.executable,
            str(pixel / "scripts/build_asset_preview.py"),
            "--asset-library",
            str(staged),
            "--output",
            str(preview),
        ]
    )
    if not preview.is_file():
        raise RuntimeError("pixel bundled asset preview was not generated")
    checks += 1

    whiteboard_project = temp / "whiteboard"
    run(
        [
            sys.executable,
            str(whiteboard / "scripts/init_whiteboard_video.py"),
            str(whiteboard_project),
            "--topic",
            "Brief to QA",
            "--audience",
            "creators",
            "--goal",
            "understand the production loop",
            "--aspect",
            "16:9",
            "--duration",
            "30",
        ]
    )
    marker = json.loads((whiteboard_project / "public/whiteboard-assets/hand-marker.json").read_text(encoding="utf-8"))
    primitives = (whiteboard_project / "src/components/WhiteboardPrimitives.tsx").read_text(encoding="utf-8")
    if (
        marker.get("width") != 941
        or marker.get("height") != 1672
        or marker.get("tip") != {"x": 114, "y": 1098}
        or "sourceWidth - sourceTipX" not in primitives
        or "scaleX(-1)" not in primitives
    ):
        raise RuntimeError("whiteboard hand marker anchor or mirror contract failed")
    run([sys.executable, str(whiteboard / "scripts/init_whiteboard_video_test.py")])
    checks += 1

    if shutil.which("godot") and shutil.which("ffmpeg") and shutil.which("ffprobe"):
        gamified_sample = json.loads(
            run(
                [
                    sys.executable,
                    str(gamified / "scripts/render_starter_sample.py"),
                    str(project),
                    "--output-dir",
                    str(project / "qa/sample"),
                    "--frames",
                    "30",
                ]
            ).stdout
        )
        pixel_sample = json.loads(
            run(
                [
                    sys.executable,
                    str(pixel / "scripts/render_asset_sample.py"),
                    str(pixel_project),
                    "--output-dir",
                    str(pixel_project / "qa/sample"),
                    "--frames",
                    "16",
                    "--fps",
                    "8",
                ]
            ).stdout
        )
        if (
            gamified_sample.get("ok") is not True
            or not any(stream.get("codec_name") == "h264" for stream in gamified_sample.get("streams", []))
            or not any(stream.get("codec_type") == "audio" for stream in gamified_sample.get("streams", []))
            or pixel_sample.get("ok") is not True
            or not any(stream.get("codec_name") == "h264" for stream in pixel_sample.get("streams", []))
        ):
            raise RuntimeError("bundled asset render smoke failed")
        checks += 2
    return checks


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

    remotion = SKILLS / "content-prod-video-compose-remotion-video"
    remotion_output = temp / "remotion"
    run(["bash", str(remotion / "scripts" / "init_project.sh"), str(remotion_output)])
    if not (remotion_output / "package-lock.json").is_file():
        raise RuntimeError("Remotion initializer did not copy the lockfile")

    return 3


def main() -> int:
    checks = syntax_checks() + help_checks() + configuration_contract() + china_social_contract() + x_public_contract()
    with tempfile.TemporaryDirectory(prefix="content-studio-smoke-") as temp_dir:
        temp = Path(temp_dir)
        checks += shared_env_contract(temp)
        checks += runtime_tool_contract(temp)
        checks += env_migration_contract(temp)
        checks += dry_runs(temp)
        checks += bundled_asset_contract(temp)
        checks += artifact_checks(temp)
    print(json.dumps({"ok": True, "checks": checks}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
