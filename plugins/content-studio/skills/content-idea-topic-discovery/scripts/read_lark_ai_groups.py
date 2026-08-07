#!/usr/bin/env python3
"""Read and summarize user-configured Lark groups via lark-cli."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_GROUPS_FILE = Path.home() / ".config" / "content-studio" / "lark-groups.json"
GROUPS: dict[str, dict[str, str]] = {}

URL_RE = re.compile(r"https?://[^\s)>\"]+")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
CARD_TITLE_RE = re.compile(r"<card\s+title=\"([^\"]+)\"")
TIME_WINDOW_RE = re.compile(r"(\d{2}/\d{2}/\d{2}[^）)]*)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
SECTION_RE = re.compile(r"^[▶▼]\s+(.+)$", re.MULTILINE)
IMAGE_RE = re.compile(r"\[Image:[^\]]+\]|\[Image\]")


@dataclass
class FetchResult:
    alias: str
    chat_id: str
    meta: dict[str, Any]
    messages: list[dict[str, Any]]
    pages_fetched: int
    has_more: bool


def load_groups(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        raise RuntimeError(
            f"Lark groups config not found: {path}. Create a JSON object mapping aliases "
            "to chat_id, name, nature, and optional mode=feed|discussion."
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid Lark groups JSON: {path}") from exc
    if not isinstance(payload, dict) or not payload:
        raise RuntimeError("Lark groups config must be a non-empty JSON object")
    result: dict[str, dict[str, str]] = {}
    for alias, value in payload.items():
        if not isinstance(alias, str) or not isinstance(value, dict):
            raise RuntimeError("Each Lark group entry must map an alias to an object")
        chat_id = value.get("chat_id")
        if not isinstance(chat_id, str) or not chat_id:
            raise RuntimeError(f"Lark group {alias!r} is missing chat_id")
        result[alias] = {
            "chat_id": chat_id,
            "name": str(value.get("name") or alias),
            "nature": str(value.get("nature") or "user-configured Lark group"),
            "mode": str(value.get("mode") or "discussion"),
        }
    return result


def run_json(cmd: list[str]) -> dict[str, Any]:
    proc = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(f"lark-cli request failed with exit code {proc.returncode}; check local authorization")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("lark-cli did not return valid JSON") from exc


def lark_cmd(profile: str | None, *parts: str) -> list[str]:
    cmd = ["lark-cli"]
    if profile:
        cmd.extend(["--profile", profile])
    cmd.extend(parts)
    return cmd


def fetch_group(alias: str, pages: int, page_size: int, profile: str | None) -> FetchResult:
    info = GROUPS[alias]
    chat_id = info["chat_id"]
    meta = run_json(
        lark_cmd(
            profile,
            "im",
            "chats",
            "get",
            "--as",
            "user",
            "--params",
            json.dumps({"chat_id": chat_id}, ensure_ascii=False),
            "--format",
            "json",
        )
    )

    messages: list[dict[str, Any]] = []
    page_token = ""
    has_more = False
    pages_fetched = 0

    for _ in range(pages):
        cmd = lark_cmd(
            profile,
            "im",
            "+chat-messages-list",
            "--as",
            "user",
            "--chat-id",
            chat_id,
            "--page-size",
            str(page_size),
            "--sort",
            "desc",
            "--format",
            "json",
        )
        if page_token:
            cmd.extend(["--page-token", page_token])
        payload = run_json(cmd)
        data = payload.get("data") or {}
        page_messages = data.get("messages") or []
        messages.extend(page_messages)
        pages_fetched += 1
        has_more = bool(data.get("has_more"))
        page_token = data.get("page_token") or ""
        if not has_more or not page_token:
            break

    return FetchResult(
        alias=alias,
        chat_id=chat_id,
        meta=meta.get("data") or meta,
        messages=messages,
        pages_fetched=pages_fetched,
        has_more=has_more,
    )


def content_of(message: dict[str, Any]) -> str:
    value = message.get("content")
    if value is None:
        value = (message.get("body") or {}).get("content")
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def clean_text(text: str) -> str:
    text = re.sub(r"</?card[^>]*>", "", text)
    text = re.sub(r"</?forwarded_messages[^>]*>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = IMAGE_RE.sub("[Image]", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def truncate(text: str, limit: int = 180) -> str:
    text = clean_text(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "..."


def extract_links(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    seen: set[str] = set()
    links: list[dict[str, str]] = []
    for msg in messages:
        content = content_of(msg)
        label_by_url = {url: label for label, url in MD_LINK_RE.findall(content)}
        for raw in URL_RE.findall(content):
            url = raw.rstrip(".,;:!?，。；：！？")
            if url in seen:
                continue
            seen.add(url)
            try:
                parsed = urlparse(url)
            except ValueError:
                continue
            links.append(
                {
                    "label": label_by_url.get(url, ""),
                    "url": url,
                    "domain": parsed.netloc,
                }
            )
    return links


def domain_counts(links: list[dict[str, str]]) -> collections.Counter[str]:
    return collections.Counter(link["domain"] for link in links if link.get("domain"))


def time_range(messages: list[dict[str, Any]]) -> tuple[str, str]:
    if not messages:
        return "", ""
    times = [str(m.get("create_time") or "") for m in messages if m.get("create_time")]
    if not times:
        return "", ""
    return min(times), max(times)


def type_counts(messages: list[dict[str, Any]]) -> collections.Counter[str]:
    return collections.Counter(str(m.get("msg_type") or "unknown") for m in messages)


def sender_counts(messages: list[dict[str, Any]]) -> collections.Counter[str]:
    counts: collections.Counter[str] = collections.Counter()
    for msg in messages:
        sender = msg.get("sender") or {}
        name = sender.get("name") or sender.get("id") or sender.get("sender_type") or "unknown"
        counts[str(name)] += 1
    return counts


def normalize_card_key(title: str, content: str) -> str:
    window = TIME_WINDOW_RE.search(title)
    if window:
        return window.group(1).replace(" ", "")
    title = re.sub(r"\d+\s*条\s*Twitter", "", title)
    sections = SECTION_RE.findall(content)
    first = sections[0] if sections else title
    return re.sub(r"\W+", "", first.lower())


def feed_cards(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    seen: set[str] = set()
    for msg in messages:
        content = content_of(msg)
        title_match = CARD_TITLE_RE.search(content)
        if not title_match:
            continue
        title = title_match.group(1)
        key = normalize_card_key(title, content)
        if key in seen:
            continue
        seen.add(key)
        sections = [clean_text(s) for s in SECTION_RE.findall(content)]
        topics = [clean_text(t) for t in BOLD_RE.findall(content)]
        cards.append(
            {
                "time": msg.get("create_time") or "",
                "title": title,
                "sections": sections[:8],
                "topics": topics[:8],
            }
        )
    return cards


def keyword_themes(messages: list[dict[str, Any]]) -> list[tuple[str, int]]:
    buckets = {
        "Models and coding agents": ["model", "agent", "claude", "codex", "gemini", "cursor"],
        "Tools and workflows": ["tool", "workflow", "automation", "skill", "plugin", "mcp"],
        "Usage, limits, and cost": ["quota", "limit", "cost", "price", "额度", "次数", "消耗", "套餐"],
        "Performance and reliability": ["slow", "error", "bug", "timeout", "慢", "报错", "卡", "网络"],
    }
    joined = "\n".join(content_of(m).lower() for m in messages)
    result: list[tuple[str, int]] = []
    for theme, words in buckets.items():
        score = sum(joined.count(word.lower()) for word in words)
        if score:
            result.append((theme, score))
    return sorted(result, key=lambda item: item[1], reverse=True)


def result_to_json(results: list[FetchResult], links_only: bool) -> dict[str, Any]:
    groups: list[dict[str, Any]] = []
    for result in results:
        links = extract_links(result.messages)
        start, end = time_range(result.messages)
        group: dict[str, Any] = {
            "alias": result.alias,
            "name": result.meta.get("name") or GROUPS[result.alias]["name"],
            "nature": GROUPS[result.alias]["nature"],
            "pages_fetched": result.pages_fetched,
            "has_more": result.has_more,
            "message_count": len(result.messages),
            "time_range": {"start": start, "end": end},
            "message_types": dict(type_counts(result.messages)),
            "links": links,
            "domains": domain_counts(links).most_common(),
        }
        if not links_only:
            if GROUPS[result.alias].get("mode") == "feed":
                group["cards"] = feed_cards(result.messages)
            else:
                group["themes"] = keyword_themes(result.messages)
                group["media_counts"] = {
                    "image": type_counts(result.messages).get("image", 0),
                    "sticker": type_counts(result.messages).get("sticker", 0),
                }
        groups.append(group)
    return {"generated_at": dt.datetime.now().isoformat(timespec="seconds"), "groups": groups}


def format_counts(counts: dict[str, int] | collections.Counter[str]) -> str:
    return ", ".join(f"{k}: {v}" for k, v in counts.items()) or "none"


def render_markdown(payload: dict[str, Any], links_only: bool, max_links: int) -> str:
    out: list[str] = []
    out.append(f"# Lark AI Groups Digest")
    out.append("")
    out.append(f"Generated: {payload['generated_at']}")
    out.append("")
    for group in payload["groups"]:
        out.append(f"## {group['name']} (`{group['alias']}`)")
        out.append("")
        out.append(f"- Nature: {group['nature']}")
        out.append(f"- Time range: {group['time_range']['start']} -> {group['time_range']['end']}")
        out.append(f"- Messages: {group['message_count']} across {group['pages_fetched']} page(s); has_more={group['has_more']}")
        out.append(f"- Message types: {format_counts(group['message_types'])}")
        if group.get("domains"):
            domains = ", ".join(f"{domain}: {count}" for domain, count in group["domains"][:8])
            out.append(f"- Link domains: {domains}")
        out.append("")

        if group["links"]:
            out.append("### Links")
            for link in group["links"][:max_links]:
                label = f"{link['label']} - " if link.get("label") else ""
                out.append(f"- {label}{link['url']}")
            if len(group["links"]) > max_links:
                out.append(f"- ... {len(group['links']) - max_links} more")
            out.append("")

        if links_only:
            continue

        if GROUPS[group["alias"]].get("mode") == "feed":
            cards = group.get("cards") or []
            out.append("### Deduped Feed Cards")
            for card in cards[:20]:
                out.append(f"- {card['time']} | {card['title']}")
                if card.get("sections"):
                    out.append(f"  Sections: {'; '.join(card['sections'][:5])}")
                if card.get("topics"):
                    out.append(f"  Topics: {'; '.join(card['topics'][:5])}")
            if not cards:
                out.append("- No feed cards parsed.")
            out.append("")
        else:
            if group.get("themes"):
                out.append("### Theme Signals")
                for theme, score in group["themes"]:
                    out.append(f"- {theme}: {score}")
                out.append("")
            media = group.get("media_counts") or {}
            if media.get("image") or media.get("sticker"):
                out.append("")
                out.append(
                    f"Media note: {media.get('image', 0)} image(s), {media.get('sticker', 0)} sticker(s) present; not interpreted without image-analysis MCP."
                )
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", default="all", help="Configured group alias, or all")
    parser.add_argument("--groups-file", default=str(DEFAULT_GROUPS_FILE))
    parser.add_argument("--pages", type=int, default=2)
    parser.add_argument("--page-size", type=int, default=50)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--links", action="store_true", help="Focus output on extracted links.")
    parser.add_argument("--max-links", type=int, default=25)
    parser.add_argument(
        "--profile",
        default=os.environ.get("LARK_CLI_PROFILE"),
        help="lark-cli profile to use. Defaults to LARK_CLI_PROFILE or the active lark-cli profile.",
    )
    return parser.parse_args()


def main() -> int:
    global GROUPS
    args = parse_args()
    if args.pages < 1:
        raise SystemExit("--pages must be >= 1")
    if not 1 <= args.page_size <= 50:
        raise SystemExit("--page-size must be between 1 and 50")

    try:
        GROUPS = load_groups(Path(args.groups_file).expanduser())
        if args.group != "all" and args.group not in GROUPS:
            raise RuntimeError(f"Unknown group alias: {args.group}. Available: {', '.join(sorted(GROUPS))}")
        aliases = list(GROUPS) if args.group == "all" else [args.group]
        results = [fetch_group(alias, args.pages, args.page_size, args.profile) for alias in aliases]
    except FileNotFoundError:
        print("lark-cli not found on PATH. Install/configure lark-cli first.", file=sys.stderr)
        return 127
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    payload = result_to_json(results, args.links)

    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(payload, args.links, args.max_links), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
