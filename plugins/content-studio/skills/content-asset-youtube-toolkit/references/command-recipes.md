# yt-dlp Command Recipes

## Useful Fields

Use `--print` with `%(id)s`, `%(title)s`, `%(channel)s`, `%(upload_date)s`, `%(duration)s`, `%(view_count)s`, `%(description)s`, `%(webpage_url)s`, and `%(thumbnail)s`.

For stable machine input, prefer `--dump-single-json` and parse only the needed fields. Metadata may contain signed media URLs; do not copy complete JSON into public logs.

## Format Selectors

- `bestvideo+bestaudio/best`: highest available quality.
- `bestvideo[height<=1080]+bestaudio/best[height<=1080]`: cap at 1080p.
- `bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]`: favor MP4/M4A compatibility.
- `bestaudio`: audio-only source before conversion.

Always run `-F` when the requested combination fails. Availability varies by video, account, region, and yt-dlp version.

## Playlists and Batches

```bash
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --playlist-start 1 --playlist-end 5 \
  --download-archive downloaded.txt \
  -o "outputs/content-studio/content-asset-youtube-toolkit/%(playlist_index)03d-%(id)s.%(ext)s" \
  "PLAYLIST_URL"
```

Use `--no-playlist` for a single video URL that also belongs to a playlist.

## Thumbnail and Chapter Metadata

```bash
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --skip-download --write-thumbnail "URL"
<plugin-root>/bin/content-studio tool yt-dlp -- --no-update --dump-single-json "URL"
```

Chapter arrays are part of JSON metadata when the uploader or YouTube provides them. Validate chapter times before using them as clip boundaries.

## Troubleshooting

- `Sign in to confirm`: retry with `--cookies-from-browser` for a user-controlled logged-in profile.
- Missing format: inspect `-F`, relax the selector, or update only through the explicit plugin setup/maintenance path.
- ffmpeg missing: install it separately; the plugin setup reports but does not invoke Homebrew or sudo.
- Subtitle missing: inspect `--list-subs`, then decide whether auto subtitles or local transcription are acceptable.
- Rate limiting: reduce request volume and avoid repeated metadata calls; do not bypass access controls.
