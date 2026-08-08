#!/usr/bin/env python3
"""Collect the public, read-only casebook evidence without cookies or publishing."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


PEXELS_ID = "6177796"
PEXELS_PAGE = "https://www.pexels.com/video/flatlay-office-table-6177796/"
PEXELS_PUBLIC_MP4 = "https://videos.pexels.com/video-files/6177796/6177796-hd_1920_1080_25fps.mp4"
YOUTUBE_URL = "https://www.youtube.com/watch?v=HFM3se4lNiw"
X_URL = "https://x.com/openaidevs/status/2041247305286996373"


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def write_json(path: Path, value: object) -> None:
    write(path, json.dumps(value, ensure_ascii=False, indent=2))


def load_shared_env() -> dict[str, str]:
    values = dict(os.environ)
    path = Path.home() / ".config" / "content-studio" / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values.setdefault(key.strip(), value.strip().strip("'\""))
    return values


def fetch_json(url: str, headers: dict[str, str] | None = None) -> dict:
    request = urllib.request.Request(url, headers=headers or {"User-Agent": "ContentStudioCasebook/0.2"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def collect_pexels(root: Path, env: dict[str, str]) -> dict:
    case = root / "cases" / "content-asset-licensed-media-finder"
    output = case / "output" / "selected-pexels"
    output.mkdir(parents=True, exist_ok=True)
    key = env.get("PEXELS_API_KEY")
    if not key:
        result = {"ok": False, "error": "PEXELS_API_KEY is not configured", "source_url": PEXELS_PAGE}
        write_json(case / "qa" / "fixed-asset.json", result)
        return result
    try:
        data = fetch_json(f"https://api.pexels.com/videos/videos/{PEXELS_ID}", {"Authorization": key})
        files = [item for item in data.get("video_files", []) if item.get("file_type") == "video/mp4"]
        candidates = [item for item in files if 720 <= int(item.get("width") or 0) <= 1280]
        selected = sorted(candidates or files, key=lambda item: abs(int(item.get("width") or 0) - 1080))[0]
        target = output / "pexels-6177796.mp4"
        request = urllib.request.Request(selected["link"], headers={"User-Agent": "ContentStudioCasebook/0.2"})
        with urllib.request.urlopen(request, timeout=90) as response, target.open("wb") as sink:
            shutil.copyfileobj(response, sink)
        result = {
            "ok": True,
            "asset_id": PEXELS_ID,
            "title": "Top view of a tidy desk setup with a laptop, notepad, and flowers.",
            "creator": (data.get("user") or {}).get("name", "Cup of Couple"),
            "source_url": PEXELS_PAGE,
            "license": "Pexels License",
            "license_url": "https://www.pexels.com/license/",
            "local_file": "output/selected-pexels/pexels-6177796.mp4",
            "width": selected.get("width"),
            "height": selected.get("height"),
            "duration": data.get("duration"),
            "download_url_stored": False,
        }
        write_json(output / "asset-manifest.json", result)
        write(case / "qa" / "license-review.md", "# License review\n\n来源为 Pexels 固定素材 6177796，作者 Cup of Couple，按 Pexels License 使用。公开 Git 摘要只保留来源、作者和许可证链接；原始媒体仅留在 Git 忽略目录。")
        return result
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as error:
        try:
            target = output / "pexels-6177796.mp4"
            request = urllib.request.Request(PEXELS_PUBLIC_MP4, headers={"User-Agent": "ContentStudioCasebook/0.2"})
            with urllib.request.urlopen(request, timeout=90) as response, target.open("wb") as sink:
                shutil.copyfileobj(response, sink)
            result = {
                "ok": True,
                "asset_id": PEXELS_ID,
                "title": "Top view of a tidy desk setup with a laptop, notepad, and flowers.",
                "creator": "Cup of Couple",
                "source_url": PEXELS_PAGE,
                "license": "Pexels License",
                "license_url": "https://www.pexels.com/license/",
                "local_file": "output/selected-pexels/pexels-6177796.mp4",
                "download_url_stored": False,
                "api_lookup_note": f"Exact-item API lookup failed ({type(error).__name__}); downloaded the public Pexels redirect target without persisting it.",
            }
            write_json(output / "asset-manifest.json", result)
            write(case / "qa" / "license-review.md", "# License review\n\n来源为 Pexels 固定素材 6177796，作者 Cup of Couple，按 Pexels License 使用。公开 Git 摘要只保留来源、作者和许可证链接；原始媒体仅留在 Git 忽略目录。")
            return result
        except urllib.error.URLError as fallback_error:
            result = {"ok": False, "error": str(fallback_error), "source_url": PEXELS_PAGE}
            write_json(case / "qa" / "fixed-asset.json", result)
            return result


def run_capture(command: list[str]) -> tuple[int, str]:
    process = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=120)
    return process.returncode, process.stdout


def collect_youtube(root: Path) -> dict:
    case = root / "cases" / "content-asset-youtube-toolkit"
    output = case / "output"
    yt_dlp = shutil.which("yt-dlp")
    if not yt_dlp:
        result = {"ok": False, "error": "yt-dlp not found", "source_url": YOUTUBE_URL}
        write_json(case / "qa" / "collection.json", result)
        return result
    client_args = ["--extractor-args", "youtube:player_client=android_vr"]
    commands = {
        "metadata": [yt_dlp, "--no-update", "--skip-download", *client_args, "--no-warnings", "--print", "%(id)s\t%(title)s\t%(channel)s\t%(upload_date)s\t%(duration)s\t%(webpage_url)s", YOUTUBE_URL],
        "formats": [yt_dlp, "--no-update", "--skip-download", *client_args, "--list-formats", YOUTUBE_URL],
        "subtitles": [yt_dlp, "--no-update", "--skip-download", *client_args, "--list-subs", YOUTUBE_URL],
    }
    results = {}
    for name, command in commands.items():
        code, content = run_capture(command)
        write(output / f"{name}.txt", content)
        results[name] = {"exit_code": code, "file": f"output/{name}.txt"}
    subs_dir = output / "subtitles"
    subs_dir.mkdir(parents=True, exist_ok=True)
    code, content = run_capture([
        yt_dlp, "--no-update", "--skip-download", *client_args, "--write-auto-subs", "--sub-langs", "en,zh-Hans,zh-Hant",
        "--sub-format", "vtt", "--paths", str(subs_dir), "--output", "%(id)s.%(ext)s", YOUTUBE_URL,
    ])
    write(case / "logs" / "subtitle-download.txt", content)
    results["subtitle_download"] = {"exit_code": code, "stored_locally": True}
    result = {"ok": results["metadata"]["exit_code"] == 0, "source_url": YOUTUBE_URL, "checks": results}
    write_json(case / "qa" / "collection.json", result)
    return result


def collect_x(root: Path) -> dict:
    case = root / "cases" / "content-asset-x-toolkit"
    api_url = "https://api.fxtwitter.com/openaidevs/status/2041247305286996373"
    try:
        data = fetch_json(api_url)
        tweet = data.get("tweet") or {}
        result = {
            "ok": bool(tweet),
            "source_url": X_URL,
            "id": str(tweet.get("id") or "2041247305286996373"),
            "author": (tweet.get("author") or {}).get("name"),
            "author_screen_name": (tweet.get("author") or {}).get("screen_name"),
            "created_at": tweet.get("created_at"),
            "text": tweet.get("text"),
            "likes": tweet.get("likes"),
            "retweets": tweet.get("retweets"),
            "replies": tweet.get("replies"),
            "third_party_metadata_bridge": "FixTweet public API; no cookies or restricted media download",
        }
        write_json(case / "output" / "public-metadata.json", result)
        write(case / "output" / "research-summary.md", "# X public post research\n\n该案例只读保存帖子元数据与研究摘要，不使用 Cookie，不下载受限媒体。帖子作为 Content Studio 选题阶段的外部公开来源；统计数字仅代表采集时快照。\n\n原始来源：" + X_URL)
        return result
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        result = {"ok": False, "error": str(error), "source_url": X_URL}
        write_json(case / "qa" / "collection.json", result)
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--only", choices=("all", "pexels", "youtube", "x"), default="all")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    env = load_shared_env()
    collectors = {"pexels": lambda: collect_pexels(root, env), "youtube": lambda: collect_youtube(root), "x": lambda: collect_x(root)}
    result = {name: callback() for name, callback in collectors.items() if args.only in ("all", name)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
