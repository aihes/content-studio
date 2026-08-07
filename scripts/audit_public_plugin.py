#!/usr/bin/env python3
"""Audit the public Content Studio plugin without network access."""

from __future__ import annotations

import json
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
    "content-asset-img-image-styles",
    "content-asset-search-media-assets",
    "content-asset-video-video-highlight-skill",
    "content-asset-x-toolkit",
    "content-asset-youtube-toolkit",
    "content-idea-living-minds-council",
    "content-idea-topic-discovery",
    "content-prod-blog-content-creator",
    "content-prod-img-ian-xiaohei-illustrations",
    "content-prod-img-social-card-maker",
    "content-prod-model3d-seed3d-model-generation",
    "content-prod-music-doubao-music-generation",
    "content-prod-video-create-robot-circle-presenter",
    "content-prod-video-gamified-tutorial-video",
    "content-prod-video-high-quality-ai-short-video",
    "content-prod-video-remotion-lottie-video",
    "content-prod-video-retro-pixel-explainer-video",
    "content-prod-video-seedance-video-generation",
    "content-prod-video-shape-morph-animation",
    "content-prod-video-whiteboard-explainer-video",
    "content-prod-voice-doubao-tts-generation",
}

MEDIA_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".svg", ".ttf", ".otf"}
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
    if manifest.get("version") != "0.2.0":
        errors.append("manifest version must be 0.2.0")
    if manifest.get("skills") != "./skills/":
        errors.append("manifest skills path must be ./skills/")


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
    check_skills(errors)
    check_tree(errors)
    check_links(errors)
    check_assets(errors)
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
