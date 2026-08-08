#!/usr/bin/env python3
"""Bounded, read-only TikHub search for public Chinese social signals."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://api.tikhub.dev"
SCHEMA_VERSION = "1"
MAX_LIMIT = 20
PLATFORMS = ("xiaohongshu", "bilibili", "douyin", "wechat", "weibo", "kuaishou", "zhihu")
WINDOWS = ("day", "week", "half-year", "all")
SORTS = ("latest", "hot", "relevance")
VERTICALS = ("all", "account", "article", "video", "news", "answer")


def compact_text(value: Any, limit: int = 240) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value or "")))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def number(value: Any) -> int | float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        parsed = float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return int(parsed) if parsed.is_integer() else parsed


def public_url(value: Any) -> str:
    text = compact_text(value, 500)
    if not text:
        return ""
    try:
        parsed = urllib.parse.urlsplit(text)
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def timestamp(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        parsed = float(value)
        if parsed <= 0:
            return ""
        if parsed > 10_000_000_000:
            parsed /= 1000
        return dt.datetime.fromtimestamp(parsed, tz=dt.timezone.utc).isoformat().replace("+00:00", "Z")
    except (TypeError, ValueError, OSError):
        return compact_text(value, 64)


def first(mapping: dict[str, Any], *paths: str) -> Any:
    for path in paths:
        value: Any = mapping
        for part in path.split("."):
            if not isinstance(value, dict) or part not in value:
                value = None
                break
            value = value[part]
        if value not in (None, "", [], {}):
            return value
    return None


def content_candidates(value: Any, platform: str, depth: int = 0) -> list[dict[str, Any]]:
    if depth > 8:
        return []
    if isinstance(value, list):
        output: list[dict[str, Any]] = []
        for item in value:
            if isinstance(item, dict):
                output.append(item)
            output.extend(content_candidates(item, platform, depth + 1))
        return output
    if not isinstance(value, dict):
        return []

    markers = {
        "xiaohongshu": ("note_card", "display_title", "note_id"),
        "bilibili": ("bvid", "arcurl", "author"),
        "douyin": ("aweme_info", "aweme_id", "statistics"),
        "wechat": ("docID", "doc_id", "exportId", "jumpInfo"),
        "weibo": ("mblog", "mid", "idstr", "screen_name"),
        "kuaishou": ("photo", "photoId", "photo_id", "caption"),
        "zhihu": ("object", "question", "voteup_count", "url_token"),
    }[platform]
    output = [value] if any(marker in value for marker in markers) else []
    for child in value.values():
        if isinstance(child, (list, dict)):
            output.extend(content_candidates(child, platform, depth + 1))
    return output


def normalize_item(platform: str, item: dict[str, Any]) -> dict[str, Any] | None:
    if platform == "xiaohongshu":
        record = item.get("note_card") or item.get("note") or item
        source_id = str(first(item, "id", "note_id") or first(record, "note_id", "id") or "")
        title = compact_text(first(record, "display_title", "title", "desc"))
        author = compact_text(first(record, "user.nickname", "user.name"), 80)
        published = timestamp(first(record, "time", "last_update_time", "publish_time"))
        metrics = {
            "likes": number(first(record, "interact_info.liked_count", "liked_count")),
            "comments": number(first(record, "interact_info.comment_count", "comments_count")),
            "collects": number(first(record, "interact_info.collected_count", "collected_count")),
        }
        url = f"https://www.xiaohongshu.com/explore/{source_id}" if source_id else ""
        content_type = compact_text(first(record, "type") or item.get("model_type"), 32)
    elif platform == "bilibili":
        record = item.get("arcurl") and item or item.get("result") or item
        source_id = str(first(record, "bvid", "aid") or "")
        title = compact_text(first(record, "title", "description"))
        author = compact_text(first(record, "author", "owner.name", "up_name"), 80)
        published = timestamp(first(record, "pubdate", "senddate", "created"))
        metrics = {
            "views": number(first(record, "play", "stat.view")),
            "likes": number(first(record, "like", "stat.like")),
            "comments": number(first(record, "review", "stat.reply")),
            "danmaku": number(first(record, "video_review", "stat.danmaku")),
        }
        url = public_url(first(record, "arcurl", "url")) or (f"https://www.bilibili.com/video/{source_id}/" if source_id else "")
        content_type = compact_text(first(record, "type", "typename"), 32) or "video"
    elif platform == "douyin":
        record = item.get("aweme_info") or item
        source_id = str(first(record, "aweme_id", "group_id") or "")
        title = compact_text(first(record, "desc", "preview_title"))
        author = compact_text(first(record, "author.nickname", "author.unique_id"), 80)
        published = timestamp(first(record, "create_time"))
        metrics = {
            "views": number(first(record, "statistics.play_count")),
            "likes": number(first(record, "statistics.digg_count")),
            "comments": number(first(record, "statistics.comment_count")),
            "shares": number(first(record, "statistics.share_count")),
            "collects": number(first(record, "statistics.collect_count")),
        }
        url = public_url(first(record, "share_url")) or (f"https://www.douyin.com/video/{source_id}" if source_id else "")
        content_type = compact_text(first(record, "aweme_type"), 32) or "video"
    elif platform == "wechat":
        source_id = str(first(item, "exportId", "docID", "doc_id") or "")
        title = compact_text(first(item, "title", "desc", "nickname"))
        author = compact_text(first(item, "nickname", "jumpInfo.nickName", "jumpInfo.nickname"), 80)
        published = timestamp(first(item, "publish_time", "create_time", "timestamp"))
        metrics = {
            "likes": number(first(item, "like_count", "likeCount")),
            "comments": number(first(item, "comment_count", "commentCount")),
        }
        url = public_url(first(item, "url", "jump_url", "jumpInfo.url"))
        content_type = compact_text(first(item, "type", "accTypeName"), 32)
    elif platform == "weibo":
        record = item.get("mblog") or item
        source_id = str(first(record, "idstr", "mid", "id") or "")
        title = compact_text(first(record, "text_raw", "text", "content"))
        author = compact_text(first(record, "user.screen_name", "screen_name"), 80)
        published = timestamp(first(record, "created_at", "created_timestamp"))
        metrics = {
            "likes": number(first(record, "attitudes_count")),
            "comments": number(first(record, "comments_count")),
            "reposts": number(first(record, "reposts_count")),
        }
        url = public_url(first(record, "url", "scheme")) or (f"https://weibo.com/detail/{source_id}" if source_id else "")
        content_type = "post"
    elif platform == "kuaishou":
        record = item.get("photo") or item
        source_id = str(first(record, "photoId", "photo_id", "id") or "")
        title = compact_text(first(record, "caption", "title", "description"))
        author = compact_text(first(record, "user_name", "user.name", "author_name"), 80)
        published = timestamp(first(record, "timestamp", "create_time"))
        metrics = {
            "views": number(first(record, "view_count", "play_count")),
            "likes": number(first(record, "like_count", "realLikeCount")),
            "comments": number(first(record, "comment_count")),
        }
        url = public_url(first(record, "share_url", "url")) or (f"https://www.kuaishou.com/short-video/{source_id}" if source_id else "")
        content_type = "video"
    else:
        record = item.get("object") or item
        question = record.get("question") if isinstance(record.get("question"), dict) else {}
        source_id = str(first(record, "id") or first(question, "id") or "")
        title = compact_text(first(record, "title", "excerpt", "content") or first(question, "title"))
        author = compact_text(first(record, "author.name", "author.fullname"), 80)
        published = timestamp(first(record, "created_time", "created", "updated_time"))
        metrics = {
            "votes": number(first(record, "voteup_count")),
            "comments": number(first(record, "comment_count")),
        }
        url = public_url(first(record, "url", "share_url"))
        content_type = compact_text(first(record, "type"), 32)

    if not title:
        return None
    return {
        "platform": platform,
        "id": source_id,
        "title": title,
        "author": author,
        "published_at": published,
        "url": url,
        "content_type": content_type,
        "metrics": {key: value for key, value in metrics.items() if value is not None},
        "evidence_boundary": "community-signal",
    }


def date_window(window: str) -> tuple[int, int]:
    end = int(time.time())
    days = {"day": 1, "week": 7, "half-year": 180}.get(window)
    return ((end - days * 86400) if days else 0, end if days else 0)


def request_spec(args: argparse.Namespace) -> dict[str, Any]:
    start, end = date_window(args.window)
    sort = args.sort
    platform = args.platform
    if platform == "xiaohongshu":
        query = {
            "keyword": args.query, "page": 1,
            "sort_type": {"latest": "time_descending", "hot": "popularity_descending", "relevance": "general"}[sort],
            "note_type": "不限", "time_filter": {"day": "一天内", "week": "一周内", "half-year": "半年内", "all": "不限"}[args.window],
            "source": "explore_feed", "ai_mode": 0,
        }
        return {"method": "GET", "path": "/api/v1/xiaohongshu/app_v2/search_notes", "query": query, "body": None, "known_cost_usd": None}
    if platform == "bilibili":
        query = {
            "keyword": args.query, "order": {"latest": "pubdate", "hot": "click", "relevance": "totalrank"}[sort],
            "page": 1, "page_size": args.limit, "duration": 0,
            "pubtime_begin_s": start, "pubtime_end_s": end,
        }
        return {"method": "GET", "path": "/api/v1/bilibili/web/fetch_general_search", "query": query, "body": None, "known_cost_usd": None}
    if platform == "douyin":
        body = {
            "keyword": args.query, "cursor": 0, "sort_type": {"latest": "2", "hot": "1", "relevance": "0"}[sort],
            "publish_time": {"day": "1", "week": "7", "half-year": "180", "all": "0"}[args.window],
            "filter_duration": "0", "content_type": "1", "search_id": "", "backtrace": "",
        }
        return {"method": "POST", "path": "/api/v1/douyin/search/fetch_general_search_v2", "query": {}, "body": body, "known_cost_usd": None}
    if platform == "wechat":
        vertical = args.vertical if args.vertical in {"all", "account", "article", "video", "news"} else "video"
        body = {
            "keyword": args.query, "business_type": vertical,
            "sort": {"latest": "latest", "hot": "hot", "relevance": "default"}[sort],
            "publish_time": {"day": "day", "week": "week", "half-year": "half_year", "all": "all"}[args.window],
            "offset": 0, "cursor": None, "raw": False,
        }
        return {"method": "POST", "path": "/api/v1/wechat_search/v2/fetch_search", "query": {}, "body": body, "known_cost_usd": 0.01}
    if platform == "weibo":
        local_now = dt.datetime.now().astimezone()
        days = {"day": 1, "week": 7, "half-year": 180}.get(args.window)
        timescope = ""
        if days:
            start_date = (local_now - dt.timedelta(days=days)).strftime("%Y-%m-%d-0")
            end_date = local_now.strftime("%Y-%m-%d-23")
            timescope = f"custom:{start_date}:{end_date}"
        query = {
            "q": args.query, "search_type": "hot" if sort == "hot" else "all",
            "include_type": "all", "timescope": timescope, "page": 1,
        }
        return {"method": "GET", "path": "/api/v1/weibo/web_v2/fetch_advanced_search", "query": query, "body": None, "known_cost_usd": None}
    if platform == "kuaishou":
        query = {
            "keyword": args.query, "pcursor": "",
            "sort_type": {"latest": "newest", "hot": "most_likes", "relevance": "all"}[sort],
            "publish_time": {"day": "one_day", "week": "one_week", "half-year": "all", "all": "all"}[args.window],
            "duration": "all",
        }
        return {"method": "GET", "path": "/api/v1/kuaishou/app/search_comprehensive", "query": query, "body": None, "known_cost_usd": None}
    vertical = args.vertical if args.vertical in {"all", "article", "video", "answer"} else "all"
    query = {
        "keyword": args.query, "offset": 0, "limit": args.limit, "show_all_topics": 0,
        "search_source": "Filter" if args.window != "all" or sort != "relevance" or vertical != "all" else "Normal",
        "search_hash_id": "", "vertical": {"all": "", "video": "zvideo"}.get(vertical, vertical),
        "sort": {"latest": "created_time", "hot": "upvoted_count", "relevance": ""}[sort],
        "time_interval": {"day": "a_day", "week": "a_week", "half-year": "half_a_year", "all": ""}[args.window],
    }
    return {"method": "GET", "path": "/api/v1/zhihu/web/fetch_article_search_v3", "query": query, "body": None, "known_cost_usd": None}


def call_provider(spec: dict[str, Any], api_key: str, base_url: str, timeout: float) -> tuple[dict[str, Any], int, int]:
    query = urllib.parse.urlencode(spec["query"])
    url = urllib.parse.urljoin(base_url.rstrip("/") + "/", spec["path"].lstrip("/"))
    if query:
        url = f"{url}?{query}"
    body = json.dumps(spec["body"], ensure_ascii=False).encode("utf-8") if spec["body"] is not None else None
    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": "Content-Studio-China-Social-Radar/1.0"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=spec["method"])
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(8 * 1024 * 1024 + 1)
        status = response.status
    elapsed_ms = int((time.monotonic() - started) * 1000)
    if len(raw) > 8 * 1024 * 1024:
        raise RuntimeError("provider response exceeded 8 MiB")
    return json.loads(raw.decode("utf-8")), status, elapsed_ms


def output_path(args: argparse.Namespace) -> Path | None:
    if args.output:
        return Path(args.output).expanduser().resolve()
    root = os.environ.get("CONTENT_STUDIO_OUTPUT_DIR", "").strip()
    if not root or args.dry_run:
        return None
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", args.query).strip("-")[:48] or "query"
    return Path(root).expanduser().resolve() / f"{args.platform}-{slug}.json"


def emit(payload: dict[str, Any], path: Path | None = None) -> None:
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        payload = {**payload, "output": str(path)}
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def fail(code: str, message: str, api_key: str = "") -> int:
    clean = compact_text(message, 300)
    if api_key:
        clean = clean.replace(api_key, "[REDACTED]")
    print(json.dumps({"ok": False, "error": {"code": code, "message": clean}}, ensure_ascii=False), file=sys.stderr)
    return 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bounded TikHub search for public Chinese social-media signals")
    parser.add_argument("--platform", required=True, choices=PLATFORMS)
    parser.add_argument("--query", required=True)
    parser.add_argument("--window", choices=WINDOWS, default="day")
    parser.add_argument("--sort", choices=SORTS, default="latest")
    parser.add_argument("--vertical", choices=VERTICALS, default="all")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--output")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-paid", action="store_true", help="Explicitly authorize one potentially billable provider call")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.query = args.query.strip()
    if not args.query or len(args.query) > 100:
        return fail("invalid-query", "query must contain 1-100 non-whitespace characters")
    if not 1 <= args.limit <= MAX_LIMIT:
        return fail("invalid-limit", f"limit must be between 1 and {MAX_LIMIT}")
    if not 1 <= args.timeout <= 60:
        return fail("invalid-timeout", "timeout must be between 1 and 60 seconds")

    spec = request_spec(args)
    request_summary = {
        "platform": args.platform, "query": args.query, "window": args.window, "sort": args.sort,
        "vertical": args.vertical if args.platform in {"wechat", "zhihu"} else None,
        "page": 1, "limit": args.limit, "endpoint": spec["path"], "provider": "tikhub",
    }
    if args.dry_run:
        emit({
            "ok": True, "schema_version": SCHEMA_VERSION, "mode": "dry-run", "request": request_summary,
            "usage": {"provider_calls": 0, "retry_count": 0, "billed": False, "known_cost_usd": spec["known_cost_usd"]},
            "results": [],
        }, output_path(args))
        return 0
    if not args.allow_paid:
        return fail("paid-call-not-authorized", "live TikHub search requires explicit --allow-paid")

    api_key = os.environ.get("TIKHUB_API_KEY", "").strip()
    if not api_key:
        return fail("missing-api-key", "TIKHUB_API_KEY is not configured")
    base_url = os.environ.get("TIKHUB_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    try:
        payload, status, elapsed_ms = call_provider(spec, api_key, base_url, args.timeout)
        business_code = payload.get("code")
        nested_error = payload.get("data", {}).get("error") if isinstance(payload.get("data"), dict) else None
        if status != 200 or business_code not in (0, 200, None) or nested_error:
            message = nested_error or payload.get("message_zh") or payload.get("message") or payload.get("msg") or "provider business error"
            raise RuntimeError(compact_text(message, 240))
        candidates = content_candidates(payload.get("data", {}), args.platform)
        normalized: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for candidate in candidates:
            item = normalize_item(args.platform, candidate)
            if not item:
                continue
            identity = (item["id"], item["title"])
            if identity in seen:
                continue
            seen.add(identity)
            normalized.append(item)
            if len(normalized) >= args.limit:
                break
        provider_message = compact_text(payload.get("message_zh") or payload.get("message"), 160)
        billed = "计费" in provider_message or "bill" in provider_message.lower() or spec["known_cost_usd"] is not None
        result = {
            "ok": True, "schema_version": SCHEMA_VERSION, "mode": "live", "request": request_summary,
            "coverage": {
                "status": "verified-provider" if normalized else "no-qualified-signal",
                "provider_candidate_objects": len(candidates), "normalized_result_count": len(normalized),
                "limitation": "TikHub results are community signals; factual claims require public primary-source verification.",
            },
            "usage": {
                "provider_calls": 1, "retry_count": 0, "billed": billed,
                "known_cost_usd": spec["known_cost_usd"], "elapsed_ms": elapsed_ms,
            },
            "results": normalized,
        }
        emit(result, output_path(args))
        return 0
    except urllib.error.HTTPError as exc:
        return fail("provider-http-error", f"TikHub returned HTTP {exc.code}", api_key)
    except urllib.error.URLError as exc:
        return fail("provider-unavailable", str(exc.reason), api_key)
    except TimeoutError:
        return fail("provider-timeout", "TikHub request timed out; the call may still have been billed", api_key)
    except (json.JSONDecodeError, RuntimeError, ValueError) as exc:
        return fail("provider-error", str(exc), api_key)


if __name__ == "__main__":
    raise SystemExit(main())
