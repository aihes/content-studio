---
name: content-prod-music-doubao-music-generation
description: Generate and use Volcengine/Doubao AI Music locally, including pure instrumental BGM for narrated videos, vocal songs, task polling, audio download, and ffmpeg-based verification or video mixing. Use when the user asks for 豆包音乐、火山 AI Music、AI 配乐、纯音乐 BGM、无歌词背景音乐、生成歌曲、给视频加音乐或替换 BGM.
---

# Doubao Music Generation

Use this skill for local Volcengine / Doubao AI Music generation and video BGM finishing.

## Defaults

- For narrated XHS/TikTok-style videos, use **pure instrumental BGM** via `create-bgm`.
- Use vocal song generation via `create-song` only when the user explicitly wants lyrics or singing.
- Keep secrets in the shared `~/.config/content-studio/.env` or the narrower `volcengine-ai-music.env`; never print or commit keys.
- Prefer postpaid for short tests. Prior local estimate was about `0.002 RMB/s`, but treat pricing as drift-prone.
- Always save request, create response, final query response, and downloaded audio under the content output directory.

## Script

Bundled script:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-music-doubao-music-generation volcengine-ai-music.py -- --help
```

Validate credentials and quota:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-music-doubao-music-generation volcengine-ai-music.py -- \
  --out-dir outputs/content-engine/music-tests/$(date +%F)-doubao-music \
  usage
```

Generate pure BGM for voiceover:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-music-doubao-music-generation volcengine-ai-music.py -- \
  --out-dir outputs/content-engine/music-tests/$(date +%F)-doubao-bgm \
  create-bgm \
  --billing postpaid \
  --version v5.0 \
  --duration 30 \
  --text '纯音乐背景音乐，无歌词，无人声，无哼唱，无口播。适合小红书知识讲解短视频，温暖、轻松、低存在感，不抢旁白。柔和钢琴、木吉他、轻微鼓刷、暖色合成器铺底，情绪积极但克制，适合循环。' \
  --poll \
  --download
```

Generate a vocal song only when requested:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-music-doubao-music-generation volcengine-ai-music.py -- \
  --out-dir outputs/content-engine/music-tests/$(date +%F)-doubao-song \
  create-song \
  --billing postpaid \
  --duration 30 \
  --model-version v4.3 \
  --genre Pop \
  --mood Dynamic/Energetic \
  --gender Female \
  --format mp3 \
  --prompt '一首轻快温暖的中文流行广告歌，适合小红书短视频。' \
  --lyrics '...' \
  --poll \
  --download
```

## Verification

After generation:

```bash
ffprobe -v error \
  -show_entries stream=codec_type,codec_name,sample_rate,channels \
  -show_entries format=duration,size \
  -of json path/to/audio

ffmpeg -hide_banner -nostats \
  -i path/to/audio \
  -af volumedetect \
  -f null -
```

For narrated video mixes, make a short BGM-only check clip if the user says the music is missing:

```bash
ffmpeg -y -i path/to/bgm.wav -t 12 \
  -af "volume=0.45,afade=t=out:st=11:d=1" \
  -c:a aac -b:a 192k final/bgm-only-check.m4a
```

## Video Mix Guidance

- Start with BGM volume around `0.25-0.45` for pure instrumental music.
- Do not overuse sidechain compression; continuous narration can suppress the BGM until it sounds absent.
- If the user asks for “music bigger”, first remove sidechain or raise music bus before regenerating music.
- Check final video with `ffprobe` and `volumedetect`.
- For a reusable ffmpeg template, read `references/video-mix.md`.

## Interface Notes

- Song APIs: `GenSongForTime` postpaid, `GenSongV4` prepaid.
- Pure BGM APIs: `GenBGMForTime` postpaid, `GenBGM` prepaid.
- Query task: `QuerySong`.
- Usage/quota: `QueryUsage`.
- Default API version: `2024-08-12`.
- Default service/region: `imagination` / `cn-beijing`.
