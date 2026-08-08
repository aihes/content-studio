---
name: content-asset-youtube-toolkit
description: Search YouTube, inspect metadata, download authorized video or audio, extract clips, and obtain available subtitles with yt-dlp. Use for 下载 YouTube 视频、提取音频、视频信息、搜索 YouTube、字幕、transcript, or preparing source media for a content production.
---

# YouTube Toolkit

Use the plugin-managed, locked `yt-dlp` for search, metadata, download, clip extraction, and subtitles. Respect copyright, platform terms, authentication boundaries, and the user's right to use the material.

## Runtime and Output

- Run `content-studio setup --profile media` explicitly before first use. It installs the locked `yt-dlp` under the versioned Content Studio runtime; `ffmpeg` and `ffprobe` are still discovered through `PATH`.
- Write files only to an explicit output path. Recommended default: `outputs/content-studio/content-asset-youtube-toolkit/`.
- Use browser cookies only when needed and only from a browser profile the user controls. Never copy, print, or commit cookie databases.
- Add `--no-update` in deterministic workflows; dependency updates belong to explicit setup or maintenance.

## Inspect Before Downloading

```bash
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --dump-single-json "URL" > metadata.json
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update -F "URL"
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --list-subs "URL"
```

If the page requires a logged-in session:

```bash
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --cookies-from-browser chrome --dump-single-json "URL"
```

Do not assume that cookies are always required; anonymous access is safer when it works.

## Download

```bash
# Best compatible MP4 package
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update \
  -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" \
  --merge-output-format mp4 \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(id)s-%(title)s.%(ext)s" \
  "URL"

# Audio only
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update -x --audio-format m4a \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(id)s.%(ext)s" \
  "URL"

# Time-bounded clip
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --download-sections "*00:01:00-00:02:00" \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(id)s-clip.%(ext)s" \
  "URL"
```

For playlists or batches, use `--download-archive` so reruns are idempotent. Avoid downloading an entire playlist when a single item is in scope.

## Search

```bash
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --flat-playlist \
  --print "%(id)s|%(title)s|%(channel)s|%(duration_string)s|%(webpage_url)s" \
  "ytsearch10:QUERY"
```

Search is a discovery step. Open the selected result, verify the uploader, date, description, and original context before treating it as a source.

## Subtitles

```bash
# Download available human subtitles without media
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --skip-download --write-subs \
  --sub-langs "zh-Hans,zh,en" --sub-format vtt \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(id)s.%(ext)s" \
  "URL"

# Allow auto-generated subtitles when no human track exists
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --skip-download --write-auto-subs \
  --sub-langs "zh-Hans,zh,en" --sub-format vtt \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(id)s.%(ext)s" \
  "URL"
```

Label auto-generated transcripts as such and verify names, numbers, and technical terms against the audio or primary text.

## Verification

1. Confirm the downloaded item ID matches the intended URL.
2. Run `ffprobe` on media deliverables and record duration, codecs, resolution, and audio presence.
3. For clips, inspect the actual start/end content; keyframe seeking can shift boundaries.
4. Preserve source URL, channel, title, upload date, license or permission basis, and local path in the production asset manifest.
5. Never publish or redistribute downloaded media merely because retrieval succeeded.

Read [references/command-recipes.md](references/command-recipes.md) for format selectors, playlists, fields, and troubleshooting.
