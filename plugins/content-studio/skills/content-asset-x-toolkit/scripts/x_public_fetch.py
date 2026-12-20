#!/usr/bin/env python3
"""Fetch one public X/Twitter URL through bounded read-only fallbacks."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


STATUS_ID = re.compile(r"/(?:[^/]+/status|i/web/status)/(\d+)(?:/|$)")
DEFAULT_TWITTERAPI_BASE = "https://api.twitterapi.io"
MAX_TEXT = 20_000


class FetchFailure(RuntimeError):
    """A privacy-safe, expected provider failure."""


def clean_text(value: Any, limit: int = MAX_TEXT) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]


def clean_url(value: Any) -> str:
    if not isinstance(value, str) or not value:
        return ""
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in {"http", "https"}:
        return ""
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))


def require_public_x_url(value: str) -> tuple[str, str]:
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme not in {"http", "https"} or (parsed.hostname or "").lower() not in {
        "x.com",
        "www.x.com",
        "twitter.com",
        "www.twitter.com",
    }:
        raise FetchFailure("URL must be a public x.com or twitter.com URL")
    canonical = urllib.parse.urlunparse(("https", parsed.hostname or "x.com", parsed.path, "", "", ""))
    match = STATUS_ID.search(parsed.path)
    return canonical, match.group(1) if match else ""


def iso_timestamp(value: Any) -> str:
    try:
        timestamp = int(value)
    except (TypeError, ValueError):
        return ""
    if timestamp <= 0:
        return ""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_ytdlp(payload: dict[str, Any], requested_url: str) -> dict[str, Any]:
    formats = payload.get("formats")
    safe_formats: list[dict[str, Any]] = []
    if isinstance(formats, list):
        for item in formats[:50]:
            if not isinstance(item, dict):
                continue
            safe_formats.append(
                {
                    "format_id": item.get("format_id"),
                    "ext": item.get("ext"),
                    "height": item.get("height"),
                    "vcodec": item.get("vcodec"),
                    "acodec": item.get("acodec"),
                }
            )
    return {
        "content": {
            "title": clean_text(payload.get("title"), 500),
            "text": clean_text(payload.get("description")),
            "author": {
                "name": clean_text(payload.get("uploader") or payload.get("channel"), 200),
                "handle": clean_text(payload.get("uploader_id"), 100),
                "url": "",
            },
            "published_at": iso_timestamp(payload.get("timestamp")),
            "language": clean_text(payload.get("language"), 40),
            "url": clean_url(payload.get("webpage_url") or payload.get("original_url")) or requested_url,
        },
        "media": {
            "id": clean_text(payload.get("id"), 200),
            "title": clean_text(payload.get("title"), 500),
            "duration": payload.get("duration"),
            "live_status": payload.get("live_status"),
            "ext": payload.get("ext"),
            "formats": safe_formats,
        },
    }


def fetch_ytdlp(url: str, *, proxy: str, timeout: int) -> dict[str, Any]:
    executable = shutil.which("yt-dlp")
    if not executable:
        raise FetchFailure("yt-dlp-not-found")
    command = [
        executable,
        "--no-update",
        "--no-progress",
        "--no-warnings",
        "--socket-timeout",
        str(timeout),
        "--retries",
        "0",
        "--extractor-retries",
        "0",
        "--dump-single-json",
        "--skip-download",
    ]
    if proxy:
        command.extend(["--proxy", proxy])
    command.append(url)
    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout + 10,
        )
    except subprocess.TimeoutExpired as exc:
        raise FetchFailure("yt-dlp-timeout") from exc
    if process.returncode != 0:
        raise FetchFailure(f"yt-dlp-exit-{process.returncode}")
    try:
        payload = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise FetchFailure("yt-dlp-invalid-json") from exc
    if not isinstance(payload, dict):
        raise FetchFailure("yt-dlp-invalid-response")
    return normalize_ytdlp(payload, url)


def integer(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize_twitterapi(tweet: dict[str, Any], requested_url: str) -> dict[str, Any]:
    author = tweet.get("author") if isinstance(tweet.get("author"), dict) else {}
    handle = clean_text(author.get("userName") or author.get("username"), 100)
    author_url = clean_url(author.get("url"))
    if not author_url and handle:
        author_url = f"https://x.com/{handle.lstrip('@')}"
    metrics = {
        key: integer(tweet.get(source))
        for key, source in (
            ("replies", "replyCount"),
            ("reposts", "retweetCount"),
            ("quotes", "quoteCount"),
            ("likes", "likeCount"),
            ("bookmarks", "bookmarkCount"),
            ("views", "viewCount"),
        )
    }
    return {
        "content": {
            "title": "",
            "text": clean_text(tweet.get("text")),
            "author": {
                "name": clean_text(author.get("name"), 200),
                "handle": handle,
                "url": author_url,
            },
            "published_at": clean_text(tweet.get("createdAt"), 100),
            "language": clean_text(tweet.get("lang"), 40),
            "url": clean_url(tweet.get("url")) or requested_url,
            "metrics": {key: value for key, value in metrics.items() if value is not None},
        }
    }


class _NoLookupRedirect(urllib.request.HTTPRedirectHandler):
    """Keep the one-call budget and API key on the configured endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_twitterapi(
    tweet_id: str,
    requested_url: str,
    *,
    api_key: str,
    base_url: str,
    timeout: int,
) -> dict[str, Any]:
    parsed_base = urllib.parse.urlparse(base_url)
    if (parsed_base.scheme != "https" or not parsed_base.hostname
            or parsed_base.username is not None or parsed_base.query or parsed_base.fragment):
        raise FetchFailure("twitterapi-invalid-base-url")
    endpoint = f"{base_url.rstrip('/')}/twitter/tweets?{urllib.parse.urlencode({'tweet_ids': tweet_id})}"
    request = urllib.request.Request(
        endpoint,
        headers={"X-API-Key": api_key, "User-Agent": "content-studio-x-toolkit/0.3.0"},
    )
    try:
        with urllib.request.build_opener(_NoLookupRedirect()).open(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise FetchFailure(f"twitterapi-http-{exc.code}") from None
    except urllib.error.URLError as exc:
        raise FetchFailure("twitterapi-network-error") from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise FetchFailure("twitterapi-invalid-response") from exc
    if not isinstance(payload, dict) or payload.get("status") == "error":
        raise FetchFailure("twitterapi-provider-error")
    tweets = payload.get("tweets")
    if not isinstance(tweets, list):
        raise FetchFailure("twitterapi-invalid-response")
    tweet = next((item for item in tweets if isinstance(item, dict) and str(item.get("id")) == tweet_id), None)
    if tweet is None:
        raise FetchFailure("twitterapi-empty-result")
    return normalize_twitterapi(tweet, requested_url)


class XHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.tweet_parts: list[str] = []
        self.article_parts: list[str] = []
        self.meta: dict[str, str] = {}
        self.times: list[str] = []
        self._in_title = False
        self._tweet_depth = 0
        self._article_depth = 0
        self._suppressed_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if self._suppressed_depth:
            self._suppressed_depth += 1
            return
        if tag in {"script", "style", "noscript"}:
            self._suppressed_depth = 1
            return
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            key = values.get("property") or values.get("name")
            if key and values.get("content"):
                self.meta[key.lower()] = values["content"]
        if tag == "time" and values.get("datetime"):
            self.times.append(values["datetime"])
        if self._tweet_depth:
            self._tweet_depth += 1
        elif values.get("data-testid") == "tweetText":
            self._tweet_depth = 1
        if self._article_depth:
            self._article_depth += 1
        elif tag == "article":
            self._article_depth = 1

    def handle_endtag(self, tag: str) -> None:
        if self._suppressed_depth:
            self._suppressed_depth -= 1
            return
        if tag == "title":
            self._in_title = False
        if self._tweet_depth:
            self._tweet_depth -= 1
        if self._article_depth:
            self._article_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._suppressed_depth:
            return
        if self._in_title:
            self.title_parts.append(data)
        if self._tweet_depth:
            self.tweet_parts.append(data)
        if self._article_depth:
            self.article_parts.append(data)


def find_kitesurf_script(explicit: Path | None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(explicit.expanduser())
    configured = os.environ.get("BROWSER_KITESURF_SKILL_DIR", "").strip()
    if configured:
        candidates.append(Path(configured).expanduser() / "scripts" / "kitesurf.py")
    codex_home = os.environ.get("CODEX_HOME", "").strip()
    if codex_home:
        candidates.append(Path(codex_home).expanduser() / "skills" / "browser-kitesurf" / "scripts" / "kitesurf.py")
    candidates.extend(
        [
            Path.home() / ".agents" / "skills" / "browser-kitesurf" / "scripts" / "kitesurf.py",
            Path.home() / ".codex" / "skills" / "browser-kitesurf" / "scripts" / "kitesurf.py",
        ]
    )
    return next((candidate.resolve() for candidate in candidates if candidate.is_file()), None)


def kitesurf_configured(script: Path | None) -> bool:
    if not script:
        return False
    if os.environ.get("CLOUDFLARE_ACCOUNT_ID") and os.environ.get("CLOUDFLARE_API_TOKEN"):
        return True
    return (script.parent.parent / ".env").is_file()


def kitesurf_html(payload: dict[str, Any]) -> str:
    result = payload.get("result")
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        for key in ("html", "content", "body"):
            if isinstance(result.get(key), str):
                return result[key]
    return ""


def normalize_kitesurf(payload: dict[str, Any], requested_url: str) -> dict[str, Any]:
    if payload.get("success") is False:
        raise FetchFailure("kitesurf-provider-error")
    rendered = kitesurf_html(payload)
    if not rendered:
        raise FetchFailure("kitesurf-empty-content")
    parser = XHtmlParser()
    parser.feed(rendered)
    title = clean_text(" ".join(parser.title_parts), 500)
    tweet_text = clean_text(" ".join(parser.tweet_parts))
    article_text = clean_text(" ".join(parser.article_parts))
    description = clean_text(parser.meta.get("og:description") or parser.meta.get("twitter:description"))
    author_name = ""
    handle = ""
    title_post_text = ""
    public_title_match = re.match(r'^(.+?)\s+on X:\s*["“](.*)["”]\s*/ X$', title)
    if public_title_match:
        author_name = clean_text(public_title_match.group(1), 200)
        title_post_text = clean_text(public_title_match.group(2))
    title_match = re.match(r"^(.+?)\s*\(@([^\)]+)\)\s*(?:on X|/ X|:)", title)
    if title_match:
        author_name = clean_text(title_match.group(1), 200)
        handle = clean_text(title_match.group(2), 100)
    if not handle:
        body_author = re.match(r"^(.+?)\s+@([A-Za-z0-9_]{1,15})\b", article_text)
        if body_author:
            author_name = clean_text(body_author.group(1), 200)
            handle = clean_text(body_author.group(2), 100)
    return {
        "content": {
            "title": title,
            "text": tweet_text or title_post_text or description or article_text,
            "author": {
                "name": author_name,
                "handle": handle,
                "url": f"https://x.com/{handle}" if handle else "",
            },
            "published_at": clean_text(parser.times[0], 100) if parser.times else "",
            "language": "",
            "url": requested_url,
        },
        "browser": {"rendered_html_bytes": len(rendered.encode("utf-8"))},
    }


def fetch_kitesurf(url: str, *, script: Path, timeout: int) -> dict[str, Any]:
    common_timeout = max(45, timeout + 20)
    try:
        verified = subprocess.run(
            [sys.executable, str(script), "verify"],
            capture_output=True,
            text=True,
            check=False,
            timeout=common_timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise FetchFailure("kitesurf-verify-timeout") from exc
    if verified.returncode != 0:
        raise FetchFailure("kitesurf-authorization-failed")
    try:
        process = subprocess.run(
            [
                sys.executable,
                str(script),
                "content",
                url,
                "--wait-until",
                "domcontentloaded",
                "--timeout",
                str(timeout * 1000),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=common_timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise FetchFailure("kitesurf-content-timeout") from exc
    if process.returncode != 0:
        raise FetchFailure("kitesurf-content-failed")
    try:
        payload = json.loads(process.stdout)
    except json.JSONDecodeError as exc:
        raise FetchFailure("kitesurf-invalid-json") from exc
    if not isinstance(payload, dict):
        raise FetchFailure("kitesurf-invalid-response")
    return normalize_kitesurf(payload, url)


def has_text(payload: dict[str, Any]) -> bool:
    return bool(clean_text(payload.get("text")))


def merge_content(base: dict[str, Any], incoming: dict[str, Any], *, prefer_incoming: bool) -> dict[str, Any]:
    merged = dict(base)
    for key, value in incoming.items():
        if key == "author" and isinstance(value, dict):
            current = merged.get("author") if isinstance(merged.get("author"), dict) else {}
            merged["author"] = merge_content(current, value, prefer_incoming=prefer_incoming)
        elif value not in (None, "", {}, []) and (prefer_incoming or merged.get(key) in (None, "", {}, [])):
            merged[key] = value
    return merged


def record_attempt(attempts: list[dict[str, Any]], provider: str, status: str, **details: Any) -> None:
    attempts.append({"provider": provider, "status": status, **details})


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Public x.com or twitter.com post, Article, or Spaces URL")
    parser.add_argument("--output", type=Path, help="Optional normalized JSON output path")
    parser.add_argument("--proxy", default="", help="Explicit proxy used only by yt-dlp")
    parser.add_argument("--timeout", type=int, default=30, choices=range(5, 91), metavar="SECONDS")
    parser.add_argument(
        "--kitesurf-timeout",
        type=int,
        default=60,
        choices=range(15, 121),
        metavar="SECONDS",
        help="Navigation timeout for the slower remote-browser fallback",
    )
    parser.add_argument("--twitterapi-base-url", default=os.environ.get("TWITTERAPI_IO_BASE_URL", DEFAULT_TWITTERAPI_BASE))
    parser.add_argument("--kitesurf-script", type=Path)
    parser.add_argument("--no-twitterapi", action="store_true", help="Explicitly skip TwitterAPI.io even when configured")
    parser.add_argument("--no-kitesurf", action="store_true", help="Explicitly skip the browser fallback")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def emit(payload: dict[str, Any], *, output: Path | None = None, error: bool = False) -> int:
    rendered = json.dumps(payload, ensure_ascii=False, indent=2)
    if output:
        destination = output.expanduser().resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
    print(rendered, file=sys.stderr if error else sys.stdout)
    return 1 if error else 0


def main() -> int:
    args = parse_args()
    try:
        url, tweet_id = require_public_x_url(args.url)
    except FetchFailure as exc:
        return emit({"ok": False, "error": {"code": str(exc)}}, error=True)

    twitter_key = os.environ.get("TWITTERAPI_IO_API_KEY", "").strip()
    kitesurf_script = find_kitesurf_script(args.kitesurf_script)
    if args.dry_run:
        return emit(
            {
                "ok": True,
                "mode": "dry-run",
                "url": url,
                "tweet_id": tweet_id or None,
                "route": ["yt-dlp", "twitterapi.io-if-key", "kitesurf-if-needed"],
                "twitterapi_configured": bool(twitter_key),
                "kitesurf_available": bool(kitesurf_script),
                "kitesurf_configured": kitesurf_configured(kitesurf_script),
                "kitesurf_timeout_seconds": args.kitesurf_timeout,
                "uses_proxy": bool(args.proxy),
                "provider_calls": 0,
            },
            output=args.output,
        )

    attempts: list[dict[str, Any]] = []
    content: dict[str, Any] = {"url": url}
    media: dict[str, Any] = {}
    browser: dict[str, Any] = {}
    source = ""
    provider_calls = 0

    try:
        provider_calls += 1
        result = fetch_ytdlp(url, proxy=args.proxy, timeout=args.timeout)
        content = merge_content(content, result.get("content", {}), prefer_incoming=False)
        media = result.get("media", {})
        source = "yt-dlp"
        record_attempt(attempts, "yt-dlp", "success", has_text=has_text(result.get("content", {})))
    except FetchFailure as exc:
        record_attempt(attempts, "yt-dlp", "failed", error=str(exc))

    if args.no_twitterapi:
        record_attempt(attempts, "twitterapi.io", "skipped-explicitly")
    elif not twitter_key:
        record_attempt(attempts, "twitterapi.io", "skipped-not-configured")
    elif not tweet_id:
        record_attempt(attempts, "twitterapi.io", "skipped-unsupported-url")
    else:
        try:
            provider_calls += 1
            result = fetch_twitterapi(
                tweet_id,
                url,
                api_key=twitter_key,
                base_url=args.twitterapi_base_url,
                timeout=args.timeout,
            )
            content = merge_content(content, result.get("content", {}), prefer_incoming=True)
            source = "twitterapi.io"
            record_attempt(attempts, "twitterapi.io", "success")
        except FetchFailure as exc:
            hint = {}
            if str(exc) == "twitterapi-http-410" and args.twitterapi_base_url.rstrip("/") == DEFAULT_TWITTERAPI_BASE:
                hint["hint"] = (
                    "TwitterAPI.io has shut down. Set TWITTERAPI_IO_BASE_URL and "
                    "TWITTERAPI_IO_API_KEY together for a compatible service or use --no-twitterapi."
                )
            record_attempt(attempts, "twitterapi.io", "failed", error=str(exc), **hint)

    if has_text(content):
        record_attempt(attempts, "kitesurf", "skipped-not-needed")
    elif args.no_kitesurf:
        record_attempt(attempts, "kitesurf", "skipped-explicitly")
    elif not kitesurf_script:
        record_attempt(attempts, "kitesurf", "skipped-not-installed")
    elif not kitesurf_configured(kitesurf_script):
        record_attempt(attempts, "kitesurf", "skipped-not-configured")
    else:
        try:
            provider_calls += 2
            result = fetch_kitesurf(url, script=kitesurf_script, timeout=args.kitesurf_timeout)
            content = merge_content(content, result.get("content", {}), prefer_incoming=False)
            browser = result.get("browser", {})
            source = "kitesurf" if has_text(result.get("content", {})) else source
            record_attempt(attempts, "kitesurf", "success", has_text=has_text(result.get("content", {})))
        except FetchFailure as exc:
            record_attempt(attempts, "kitesurf", "failed", error=str(exc))

    usable = has_text(content) or bool(media.get("id") or media.get("title"))
    payload = {
        "ok": usable,
        "status": "pass" if has_text(content) else ("partial" if usable else "fail"),
        "url": url,
        "tweet_id": tweet_id or None,
        "source": source or None,
        "content": content,
        "media": media,
        "browser": browser,
        "attempts": attempts,
        "usage": {"provider_calls": provider_calls, "retries": 0},
    }
    return emit(payload, output=args.output, error=not usable)


if __name__ == "__main__":
    raise SystemExit(main())
