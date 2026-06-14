---
name: doubao-tts-generation
description: Generate Mandarin Chinese voiceover with Volcengine/Doubao TTS locally, especially OfferMe/XHS short-video narration. Use when the user asks for 豆包 TTS、火山语音、中文配音、旁白、口播、生成音频、重新配音、换音色、06 小何 2.0, or mixing TTS into a video.
---

# Doubao TTS Generation

Use this skill for Chinese narration and voiceover with Volcengine / Doubao TTS.

## Defaults

- Provider: Volcengine / Doubao TTS.
- API route: V3 SSE.
- Resource: `seed-tts-2.0`.
- Model: `seed-tts-2.0-standard`.
- Default approved voice: `06 小何 2.0`.
- Default voice ID: `zh_female_xiaohe_uranus_bigtts`.
- Default config file: `~/.config/offer-compass-content/volcengine-tts.env`.
- Do not print, commit, or copy API keys. The env file should be mode `600`.
- For Mandarin social videos, do not default to ElevenLabs. Use Doubao TTS first unless the user asks otherwise.

## Script

Bundled script:

```bash
python3 scripts/synthesize-volcengine-tts.py --help
```

Generate a voiceover from text:

```bash
python3 scripts/synthesize-volcengine-tts.py \
  --text "普通人学 AI，先别收藏一百个工具。先选一个今天就能完成的小任务。" \
  --output outputs/tts/doubao-xiaohe-sample.mp3 \
  --api-version v3-sse \
  --resource-id seed-tts-2.0 \
  --model seed-tts-2.0-standard \
  --voice zh_female_xiaohe_uranus_bigtts \
  --emotion professional \
  --emotion-scale 4 \
  --speed 0.98 \
  --sample-rate 44100 \
  --format mp3
```

Generate from a script file:

```bash
python3 scripts/synthesize-volcengine-tts.py \
  --text-file audio/voiceover.txt \
  --output audio/voiceover-xiaohe.mp3 \
  --speed 1.0 \
  --sample-rate 44100 \
  --format mp3
```

## Voice And Speed Guidance

- `0.92-0.96`: calm commercial narration, slower and more polished.
- `0.98-1.04`: XHS explainer speed; usually best for short videos.
- `1.08+`: only for energetic shorts; can sound rushed.
- If the user says the voice is slow, try `1.04` first.
- If it sounds like reading a script, shorten sentences before changing voices.

Known useful voices:

- `zh_female_xiaohe_uranus_bigtts`: approved default, `06 小何 2.0`.
- `zh_female_sophie_uranus_bigtts`: preferred melancholic / sad narration voice from the 2026-06-04 audition batch.
- `zh_female_qingxinnvsheng_uranus_bigtts`: clean, professional baseline.
- `zh_female_shuangkuaisisi_uranus_bigtts`: brighter creator-style voice.
- `zh_female_tianmeixiaoyuan_uranus_bigtts`: sweeter, more casual voice.
- `zh_female_vv_uranus_bigtts`: useful for mixed Chinese-English scripts.

For sad / melancholic emotional shorts, start with `zh_female_sophie_uranus_bigtts`, `--emotion sad`, `--speed 0.84`, `--pitch 0.90`, then adjust duration to fit the edit.
For official multi-emotion auditions, keep `--emotion sad` fixed and A/B `--emotion-scale` first:

- `--emotion-scale 3`: softer sadness, less theatrical.
- `--emotion-scale 4`: natural sad baseline.
- `--emotion-scale 5`: heavier sadness; can become role-play-like on some voices.

The 2026-06-04 official-page pass found usable sad outputs for `爽快思思`, `阳光青年`, `魅力女友`, and `柔美女友`. `北京小爷` was listed as multi-emotion on the product page, but the attempted sad output was effectively empty, so do not use it for sad narration unless revalidated.

## XHS Low Melancholy Narration Style

For the XHS style the user referenced from `<user-provided-reference-video>`, do not clone the source voice unless the speaker has explicitly authorized it. Recreate the style instead:

- Low, tired male narration.
- Cantonese / Hong Kong Mandarin flavor, but not exaggerated.
- Close-mic, intimate, night-time monologue feel.
- Sad and exhausted, but restrained; no crying performance.
- Short phrases with heavy pauses.
- Thick melancholic BGM underneath.
- Strong short-video mastering: compressed voice, ducked BGM, final limiting.

Preset TTS alone usually only gets part of this effect. The preferred route is authorized voice clone + `context_texts` + short-sentence script + post-processing.

For Doubao voice clone 2.0, use a clean authorized prompt sample:

- `14-30s`, WAV preferred.
- Single speaker, low noise, no BGM.
- Emotion consistent with the target style.
- If a Cantonese / Hong Kong Mandarin flavor is desired, the prompt sample should naturally contain it.

Useful `context_texts` guidance:

```json
["用低沉、疲惫、克制、很难过但不要哭腔的语气，像夜里一个人轻声说话一样演绎下面这句话："]
```

The local synthesis script supports this through repeated `--context-text` flags.

## Script Preparation

Before synthesis, rewrite text for spoken Mandarin:

- `HR` -> `招聘负责人`
- `PDF` -> `简历附件`
- `JD` -> `岗位描述`
- `source link` -> `来源链接`
- `CTA` -> `行动入口`
- Avoid long clauses. Use short spoken sentences.
- For product names like `OfferMe`, listen after synthesis. If it sounds odd, rewrite as a Chinese explanation in the spoken script.

For more rewriting examples, read `references/spoken-script.md`.

## Verification

After synthesis:

```bash
/opt/homebrew/bin/ffprobe -v error \
  -show_entries stream=codec_type,codec_name,sample_rate,channels \
  -show_entries format=duration,size \
  -of json audio/voiceover-xiaohe.mp3

/opt/homebrew/bin/ffmpeg -hide_banner -nostats \
  -i audio/voiceover-xiaohe.mp3 \
  -af volumedetect \
  -f null -
```

For social video publishing, final mixed audio should usually become AAC, 44100Hz, stereo.

## Video Workflow

1. Write or rewrite `audio/voiceover.txt`.
2. Generate `audio/voiceover-xiaohe.mp3`.
3. Verify duration and volume.
4. Mix with visual-only MP4 and optional BGM.
5. If BGM is needed, use `doubao-music-generation` and prefer pure BGM.

Read `references/video-voiceover-mix.md` for ffmpeg templates.
