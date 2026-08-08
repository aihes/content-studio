---
name: content-prod-video-seedance-video-generation
description: Generate premium short videos with Volcengine Ark / Doubao Seedance, including text-to-video, first-frame/last-frame image-to-video, public OSS asset URLs, task polling/download, and local post-production. Use when the user asks for Seedance、豆包 Seedance、火山 Ark 视频、首尾帧补全、高质量商业视频、AI 视频镜头、生成商业片、图片生成视频, or fixing/finishing a paid Seedance output.
---

# Seedance Video Generation

Use this skill for paid premium video generation with Volcengine Ark / Doubao Seedance.

## Golden Rules

- Seedance is expensive. Use it only when premium motion or commercial B-roll is justified.
- Do not use Seedance as the daily content engine. Routine XHS content should use imagegen carousels, screen recordings, Doubao TTS, Doubao BGM, and ffmpeg.
- Generate picture only by default: `generate_audio=false`.
- Add voiceover, BGM, ambience, subtitles, overlays, and codecs locally after generation.
- Never regenerate paid Seedance output just to fix audio, pacing, subtitles, or container compatibility.
- Keep secrets in the shared `~/.config/content-studio/.env` or the narrower `seedance.env`; never print or commit the Ark key.
- Public reference images must be uploaded to OSS or another public URL first. TOS/internal URLs are not a reliable public input.

## Local Config

Default env file:

```text
~/.config/content-studio/seedance.env
```

Expected keys:

```text
ARK_API_KEY
ARK_CONTENT_GENERATION_ENDPOINT
SEEDANCE_MODEL
SEEDANCE_DEFAULT_RATIO
SEEDANCE_DEFAULT_DURATION
SEEDANCE_DEFAULT_WATERMARK
```

Current default model:

```text
doubao-seedance-2-0-260128
```

## Script

Bundled script:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-seedance-video-generation seedance-task.py -- --help
```

Typical output package:

```text
outputs/content-studio/content-prod-video-seedance-video-generation/YYYY-MM-DD-slug/
  prompt.md
  logs/request.json
  logs/create-response.json
  logs/latest-task-response.json
  raw/
  frames/
  final/
```

## Create A Picture-Only Video

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-seedance-video-generation seedance-task.py -- \
  --prompt-file outputs/content-studio/content-prod-video-seedance-video-generation/YYYY-MM-DD-slug/prompt.md \
  --output-dir outputs/content-studio/content-prod-video-seedance-video-generation/YYYY-MM-DD-slug \
  --ratio 9:16 \
  --duration 8 \
  --resolution 720p \
  --video-name seedance-raw.mp4 \
  --poll
```

Important: omit `--generate-audio` unless the user explicitly wants native model audio.

## First / Last Frame Workflow

For a controlled commercial transformation:

1. Generate first and last frame images.
2. Upload both images to public OSS URLs.
3. Call Seedance with `--first-frame-url` and `--last-frame-url`.
4. Keep text overlays local; do not ask Seedance to render Chinese titles or domain names.

Example:

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-seedance-video-generation seedance-task.py -- \
  --prompt-file outputs/content-studio/content-prod-video-seedance-video-generation/YYYY-MM-DD-slug/prompt.md \
  --output-dir outputs/content-studio/content-prod-video-seedance-video-generation/YYYY-MM-DD-slug \
  --first-frame-url "https://public.example.com/first.png" \
  --last-frame-url "https://public.example.com/last.png" \
  --ratio 9:16 \
  --duration 8 \
  --resolution 720p \
  --video-name seedance-first-last-raw.mp4 \
  --poll
```

Read `references/prompting-and-assets.md` before writing first/last-frame prompts.

## Local Finishing

After the raw video is downloaded:

1. Extract/check preview frames.
2. Add Chinese titles, CTA, and domain overlays locally.
3. Generate Mandarin voiceover with `$content-prod-voice-doubao-tts-generation`.
4. Generate pure BGM with `$content-prod-music-doubao-music-generation` when useful.
5. Export social upload MP4: H.264 + AAC + `+faststart`.
6. Optionally export local edit master: ProRes MOV + PCM audio.

Read `references/postprocess-and-verify.md` for ffmpeg templates and checks.

## Verification

Always verify final deliverables:

```bash
ffprobe -v error \
  -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -show_entries format=duration,size \
  -of json final/video.mp4

ffmpeg -hide_banner -nostats \
  -i final/video.mp4 \
  -af volumedetect \
  -f null -
```

Pass criteria:

- final MP4 has a video stream and an audio stream;
- H.264 video, AAC audio, 44100Hz stereo;
- no dead-silent ending unless intentionally silent;
- captions/titles do not cover the core visual;
- package zip passes `unzip -t`.

## Cost Discipline

Before calling Seedance, make sure the brief has:

- one clear hook;
- one concrete visual transformation or action;
- final target platform and aspect ratio;
- duration justified, usually `8s` for first tests;
- public asset URLs if using images;
- a reason ordinary image/video composition is not enough.
