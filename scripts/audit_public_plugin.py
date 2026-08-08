#!/usr/bin/env python3
"""Audit the public Content Studio plugin without network access."""

from __future__ import annotations

import json
import hashlib
import re
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "content-studio"
SKILLS = PLUGIN / "skills"
MAX_COMPRESSED_BYTES = 25 * 1024 * 1024

EXPECTED_SKILLS = {
    "content-asset-img-imagegen-style-library",
    "content-asset-licensed-media-finder",
    "content-asset-video-video-highlight-skill",
    "content-asset-x-toolkit",
    "content-asset-youtube-toolkit",
    "content-idea-living-minds-council",
    "content-idea-ai-news-radar",
    "content-idea-china-social-radar",
    "content-prod-blog-content-creator",
    "content-prod-img-imagegen-ian-xiaohei-illustrations",
    "content-prod-img-html-css-social-card-renderer",
    "content-prod-model3d-seed3d-model-generation",
    "content-prod-music-doubao-music-generation",
    "content-prod-video-add-robot-presenter-overlay",
    "content-prod-video-create-gamified-tutorial",
    "content-prod-video-compose-remotion-video",
    "content-prod-video-create-retro-pixel-explainer",
    "content-prod-video-generate-seedance-shot",
    "content-prod-video-create-shape-morph-effect",
    "content-prod-video-create-whiteboard-explainer",
    "content-prod-voice-doubao-tts-generation",
}

MEDIA_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".svg", ".ttf", ".otf", ".glb", ".ogg"}
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".js", ".mjs", ".ts", ".tsx", ".sh", ".html", ".css", ".env", ""}
FORBIDDEN_PARTS = {"node_modules", ".venv", "venv", "__pycache__", "outputs", "output", "logs", "log", ".cache"}
FORBIDDEN_TEXT = {
    "legacy agents skill root": re.compile(r"~?/?.*\.agents/skills|AGENT_SKILLS_ROOT"),
    "machine-specific package manager path": re.compile(r"/opt/homebrew/"),
    "personal absolute home": re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/"),
    "internal host": re.compile(r"(?i)(?:\.byted\.org\b|\.internal\b|\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b)"),
    "private connector path": re.compile(r"(?i)(?:/etc/codex|knowflow-content-ingestion|knowflow-x-connector)"),
    "private chat identifier": re.compile(r"\boc_[0-9a-f]{12,}\b"),
    "personal identity preset": re.compile(r"(?i)\baihe\b|艾贺"),
    "personal knowledge-base output": re.compile(r"Documents/Obsidian|1-Projects/gamified-tutorial-videos"),
    "obsolete unnamespaced Skill path": re.compile(r"skills/(?:search-media-assets|video-highlight-skill|doubao-(?:tts|music)-generation|seedance-video-generation|ian-xiaohei-illustrations|tiktok-video-generator)/"),
}
SECRET_ASSIGNMENT = re.compile(
    r"(?i)(?:api[_-]?key|access[_-]?token|secret(?:_access_key)?|cookie|password)[ \t]*[:=][ \t]*[\"']?([A-Za-z0-9_./+~-]{16,})"
)
SECRET_PREFIX = re.compile(r"(?i)\b(?:sk|ak)-[A-Za-z0-9_-]{12,}\b")
BEARER_LITERAL = re.compile(r"(?i)\bBearer[ \t]+[A-Za-z0-9._=+-]{24,}\b")
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def text_files() -> list[Path]:
    return [path for path in PLUGIN.rglob("*") if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES]


def check_manifest(errors: list[str]) -> None:
    manifest_path = PLUGIN / ".codex-plugin" / "plugin.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid plugin manifest: {exc}")
        return
    if manifest.get("name") != "content-studio":
        errors.append("manifest name must be content-studio")
    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"0\.3\.1(?:\+codex\.[0-9A-Za-z.-]+)?", version):
        errors.append("manifest version must be 0.3.1 with only an optional +codex.<cachebuster> suffix")
    if manifest.get("skills") != "./skills/":
        errors.append("manifest skills path must be ./skills/")


def check_runtime_tools(errors: list[str]) -> None:
    lock_path = PLUGIN / "runtime" / "tools.lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        yt_dlp = lock["tools"]["yt-dlp"]
        darwin = yt_dlp["darwin"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        errors.append(f"invalid runtime tool lock: {exc}")
        return
    if yt_dlp.get("version") != yt_dlp.get("minimum_version"):
        errors.append("yt-dlp locked and minimum versions must match for 0.3.1")
    if not str(darwin.get("url", "")).startswith("https://github.com/yt-dlp/yt-dlp/releases/download/"):
        errors.append("yt-dlp lock must use an official GitHub release asset")
    if not re.fullmatch(r"[0-9a-f]{64}", str(darwin.get("sha256", ""))):
        errors.append("yt-dlp lock must contain a SHA-256 digest")
    if not isinstance(darwin.get("size"), int) or darwin["size"] <= 0:
        errors.append("yt-dlp lock must contain a positive asset size")


def check_skills(errors: list[str]) -> None:
    actual = {path.name for path in SKILLS.iterdir() if path.is_dir()}
    if actual != EXPECTED_SKILLS:
        errors.append(f"skill allowlist mismatch; missing={sorted(EXPECTED_SKILLS - actual)} extra={sorted(actual - EXPECTED_SKILLS)}")
    for name in sorted(actual):
        skill_md = SKILLS / name / "SKILL.md"
        agent_yaml = SKILLS / name / "agents" / "openai.yaml"
        if not skill_md.is_file():
            errors.append(f"{name}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        lines = text.splitlines()
        if len(lines) > 500:
            errors.append(f"{name}: SKILL.md exceeds 500 lines ({len(lines)})")
        match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not match:
            errors.append(f"{name}: invalid frontmatter delimiters")
        else:
            frontmatter = match.group(1)
            keys = set(re.findall(r"^([A-Za-z0-9_-]+):", frontmatter, re.M))
            if keys != {"name", "description"}:
                errors.append(f"{name}: frontmatter keys must be name and description, got {sorted(keys)}")
            found_name = re.search(r"^name:\s*[\"']?([^\n\"']+)", frontmatter, re.M)
            if not found_name or found_name.group(1).strip() != name:
                errors.append(f"{name}: frontmatter name does not match directory")
        if not agent_yaml.is_file():
            errors.append(f"{name}: missing agents/openai.yaml")
        else:
            agent_text = agent_yaml.read_text(encoding="utf-8")
            if "interface:" not in agent_text or f"${name}" not in agent_text:
                errors.append(f"{name}: openai.yaml must contain interface and exact ${name} prompt")


def check_tree(errors: list[str]) -> None:
    for path in PLUGIN.rglob("*"):
        relative = path.relative_to(PLUGIN)
        if any(part in FORBIDDEN_PARTS for part in relative.parts):
            errors.append(f"forbidden generated path: {relative}")
        if path.is_file() and (path.name == ".env" or (path.suffix == ".env" and path.name != ".env.example")):
            errors.append(f"forbidden env file: {relative}")
        if path.is_file() and path.stat().st_size > 10 * 1024 * 1024:
            errors.append(f"individual file exceeds 10 MB: {relative}")

    for path in text_files():
        relative = path.relative_to(PLUGIN)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in FORBIDDEN_TEXT.items():
            if pattern.search(text):
                errors.append(f"{relative}: contains {label}")
        for match in SECRET_ASSIGNMENT.finditer(text):
            value = match.group(1)
            if value.lower() not in {"replace_me", "placeholder", "your_token_here"}:
                errors.append(f"{relative}: contains a credential-like assignment")
        if SECRET_PREFIX.search(text):
            errors.append(f"{relative}: contains a credential-like prefix")
        if BEARER_LITERAL.search(text):
            errors.append(f"{relative}: contains a hard-coded bearer value")


def check_links(errors: list[str]) -> None:
    for path in PLUGIN.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for target in MARKDOWN_LINK.findall(text):
            clean = target.strip().split("#", 1)[0]
            if not clean or clean.startswith(("http://", "https://", "mailto:", "/")) or "{" in clean:
                continue
            if clean.startswith("<") and clean.endswith(">"):
                clean = clean[1:-1]
            if not (path.parent / clean).resolve().exists():
                errors.append(f"{path.relative_to(PLUGIN)}: broken relative link {target}")


def check_assets(errors: list[str]) -> None:
    registry_path = PLUGIN / "asset-provenance.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        entries = registry["assets"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        errors.append(f"invalid asset provenance registry: {exc}")
        return
    prefixes = []
    for entry in entries:
        if not all(isinstance(entry.get(key), str) and entry[key].strip() for key in ("prefix", "source", "license")):
            errors.append("asset provenance entry missing prefix/source/license")
            continue
        prefixes.append(entry["prefix"])
    for path in PLUGIN.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in MEDIA_SUFFIXES:
            continue
        relative = path.relative_to(PLUGIN).as_posix()
        if not any(relative.startswith(prefix) for prefix in prefixes):
            errors.append(f"asset has no provenance entry: {relative}")


def check_asset_pack_manifests(errors: list[str]) -> None:
    manifests = [
        SKILLS / "content-prod-video-create-gamified-tutorial" / "assets" / "starter-pack" / "manifest.json",
        SKILLS / "content-prod-video-create-retro-pixel-explainer" / "assets" / "agent-workshop" / "manifest.json",
    ]
    for manifest_path in manifests:
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            files = payload["files"]
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
            errors.append(f"invalid asset pack manifest {manifest_path.relative_to(PLUGIN)}: {exc}")
            continue
        if payload.get("schema_version") != 1 or payload.get("redistribution_allowed") is not True:
            errors.append(f"asset pack is not publicly redistributable: {manifest_path.relative_to(PLUGIN)}")
        root = manifest_path.parent
        expected: set[str] = set()
        total_bytes = 0
        for entry in files:
            relative = entry.get("path")
            if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
                errors.append(f"invalid asset path in {manifest_path.relative_to(PLUGIN)}: {relative!r}")
                continue
            expected.add(relative)
            path = root / relative
            if not path.is_file():
                errors.append(f"missing bundled asset: {path.relative_to(PLUGIN)}")
                continue
            actual_bytes = path.stat().st_size
            actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            total_bytes += actual_bytes
            if actual_bytes != entry.get("bytes") or actual_sha != entry.get("sha256"):
                errors.append(f"bundled asset hash mismatch: {path.relative_to(PLUGIN)}")
            if not entry.get("license") or entry.get("redistribution_allowed") is not True:
                errors.append(f"bundled asset license metadata missing: {path.relative_to(PLUGIN)}")
        actual = {
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file() and path.name != "manifest.json"
        }
        if actual != expected:
            errors.append(
                f"asset pack file list mismatch in {manifest_path.relative_to(PLUGIN)}; "
                f"missing={sorted(expected - actual)} extra={sorted(actual - expected)}"
            )
        if payload.get("file_count") != len(expected) or payload.get("total_bytes") != total_bytes:
            errors.append(f"asset pack totals mismatch: {manifest_path.relative_to(PLUGIN)}")


def compressed_size() -> int:
    with tempfile.TemporaryDirectory(prefix="content-studio-audit-") as temp:
        archive = Path(temp) / "content-studio.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zipped:
            for path in sorted(PLUGIN.rglob("*")):
                if path.is_file():
                    zipped.write(path, path.relative_to(PLUGIN))
        return archive.stat().st_size


def main() -> int:
    errors: list[str] = []
    check_manifest(errors)
    check_runtime_tools(errors)
    check_skills(errors)
    check_tree(errors)
    check_links(errors)
    check_assets(errors)
    check_asset_pack_manifests(errors)
    size = compressed_size()
    if size >= MAX_COMPRESSED_BYTES:
        errors.append(f"compressed plugin is {size} bytes; limit is {MAX_COMPRESSED_BYTES}")
    payload = {
        "ok": not errors,
        "skill_count": len([path for path in SKILLS.iterdir() if path.is_dir()]),
        "compressed_bytes": size,
        "limit_bytes": MAX_COMPRESSED_BYTES,
        "errors": errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
