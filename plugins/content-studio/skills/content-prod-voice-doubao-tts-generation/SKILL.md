---
name: content-prod-voice-doubao-tts-generation
description: Generate and master Mandarin voiceover with Volcengine Doubao TTS, including deterministic JSON output, loudness normalization, optional quiet music beds, and video mix guidance. Use for 豆包 TTS、火山语音、中文配音、旁白、口播、声音增强、响度归一化, or mixing narration into video.
---

# Doubao TTS Generation

Generate narration only with a voice the user is authorized to use. This public Skill defaults to an official generic Mandarin voice and never bundles cloned-voice identifiers or credentials.

## Runtime Contract

- Credentials: shared `~/.config/content-studio/.env` or narrower `volcengine-tts.env`.
- Precedence: command-line arguments, process environment, explicit env file, repository `.env`, provider file, shared user `.env`, public defaults.
- Output: always pass `--output`; the plugin runner supplies `outputs/content-studio/content-prod-voice-doubao-tts-generation/` when omitted at the runner layer.
- Success: exit `0` and print JSON with `ok: true`.
- Failure: exit non-zero and print a redacted JSON error to stderr.

Example configuration:

```dotenv
VOLC_TTS_API_KEY=
VOLC_TTS_API_VERSION=v3-sse
VOLC_TTS_RESOURCE_ID=seed-tts-2.0
VOLC_TTS_VOICE=zh_female_xiaohe_uranus_bigtts
VOLC_TTS_MODEL=seed-tts-2.0-standard
```

## Generate Narration

```bash
<plugin-root>/bin/content-studio run \
  content-prod-voice-doubao-tts-generation synthesize-volcengine-tts.py -- \
  --text "先说结论，再给证据。" \
  --output outputs/content-studio/content-prod-voice-doubao-tts-generation/voiceover.wav \
  --format wav \
  --sample-rate 44100 \
  --speed 1.0 \
  --mastering-preset enhanced
```

The V3 SSE route defaults to:

- resource `seed-tts-2.0`
- voice `zh_female_xiaohe_uranus_bigtts`
- model `seed-tts-2.0-standard`

Override these only through explicit arguments or user-owned configuration. For an approved custom voice, keep its identifier in the local env file.

Use `scripts/synthesize-volcengine-tts-ws.py` only when bidirectional streaming is specifically required; it needs the locked `websockets` dependency installed by `setup --profile media` or `all`.

## Mastering

- `none`: preserve the provider output.
- `enhanced`: normalize spoken audio for video delivery.
- `quiet-bed`: normalize speech and mix a user-provided music bed at a restrained level.

Read [references/mastering-presets.md](references/mastering-presets.md) for the signal chain and [references/video-voiceover-mix.md](references/video-voiceover-mix.md) for ffmpeg delivery recipes.

## Speech Direction

Use `--context-text` only when the selected provider model supports it. Prefer style descriptions such as:

```text
用自然、清晰、克制的中文视频讲解语气来说；关键判断处稍微加重，但不要喊叫或使用播音腔。
```

Read [references/spoken-script.md](references/spoken-script.md) before rewriting narration for pace. Do not imitate a real person's identity or voice without authorization.

## Validation

1. Inspect the returned JSON; do not treat a created file alone as success.
2. Use `ffprobe` to confirm codec, sample rate, channels, and duration.
3. Listen to the final mastered file for clipped consonants, pauses, and pronunciation.
4. For video, validate the final muxed artifact rather than only the standalone narration.

Never print credentials, authorization headers, or complete provider responses.
