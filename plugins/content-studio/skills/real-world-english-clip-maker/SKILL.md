---
name: real-world-english-clip-maker
description: Search real-world English videos, tutorials, demos, captions, and source pages for a phrase, word, or sentence pattern; extract short source-backed clips or transcript examples; create a Chinese explainer short with TTS, subtitles, source notes, and Xiaohongshu-ready title/copy/tags. Use when the user asks to 搜索视频素材, 用真实素材讲解英语, 找外部素材学英语, make an English clip explainer, or make a phrase-learning XHS video from real-world source material.
---

# Real World English Clip Maker

Use this skill to teach an English phrase, word, or sentence pattern through authentic source material instead of invented examples.

This is different from `english-word-theater-video`: use that skill for fictional two-person memory scenes; use this skill when the user wants real external clips, tutorials, demos, captions, or source-backed usage examples.

## Default Output

- Platform: Xiaohongshu / TikTok vertical learning short.
- Format: `720x1280`, H.264 MP4 + AAC audio, `+faststart`.
- Duration: usually `45-75s`; pattern lessons with several reusable examples may go `75-90s` if compressing to 60s would make the narration feel rushed.
- Language: Chinese explanation with the English phrase and examples on screen.
- Also deliver: source list, local source notes, XHS title/copy/tags.
- Default workspace path:

```text
outputs/content-engine/video-batches/YYYY-MM-DD-<phrase-slug>/
  source/
  subs/
  clips/
  cards/
  audio/
  teaching-clips/
  final/
  frames/
  logs/
  source-note.md
  xhs-copy.md
```

## Source Strategy

Search for the target expression in places where it naturally appears:

- official training videos;
- product demos;
- software tutorials;
- data/dashboard/Excel/BI walkthroughs;
- talks, lectures, help docs, captions, and transcripts.

Good query templates:

```text
"<phrase>" tutorial
"<phrase>" dashboard
"<phrase>" demo
"<phrase>" transcript
"<phrase>" captions
"<phrase>" site:*.edu
"<phrase>" site:*.gov
"<phrase>" site:youtube.com
```

For business/data expressions, also try:

```text
"<phrase>" excel
"<phrase>" pivot table
"<phrase>" business intelligence
"<phrase>" product demo
"<phrase>" workflow
```

Prefer sources that provide captions, transcripts, or short direct videos. If the phrase appears only in a long or copyrighted entertainment clip, use it as research and recreate the visual instead of relying on the full clip.

## Contextual Stock Video B-roll

For sentence-pattern lessons, exact video evidence for every example may not exist or may not be worth the copyright risk. In that case, combine source-backed grammar/examples with contextual stock video B-roll rather than falling back immediately to static images.

Use this when:

- the target is a general pattern such as `It is common to ...` or `It is common for A to do B`;
- the value is in reusable examples, not in proving one exact quote from a source clip;
- the visual scene can make the situation obvious, such as office work, coding, meetings, learning, project planning, or dashboards;
- the stock video page and license are identifiable.

Good source priorities:

- Mixkit / Pexels / Pixabay videos with clear license pages and direct MP4 downloads;
- official product demo B-roll or public training clips;
- short clips with simple composition and negative space for overlays.

Record both the page URL and the asset URL in `source-note.md`, plus whether the clip has an audio stream. Do not treat stock B-roll as phrase evidence; label it as visual context.

## Image Background Fallback

If no suitable video clip is available, or if using a third-party video would create too much copyright/platform risk, make a photo-background card video instead of a plain white slide deck.

Search for scene images that make the phrase immediately understandable. The image is not the evidence for the phrase; it is the context that helps the viewer feel the situation.

Good image source priorities:

- Unsplash, Pexels, Wikimedia Commons, official press/media libraries with clear reuse terms;
- realistic workplace, meeting, software, classroom, dashboard, negotiation, or daily-life scenes;
- diverse but natural people and environments matching the phrase domain;
- images with open space for overlays, shallow depth of field, or simple composition.

Image search templates:

```text
<domain> <situation> photo
<phrase meaning> meeting discussion photo
<domain> people discussing laptop photo
<domain> whiteboard planning photo
<domain> negotiation table photo
site:unsplash.com/photos <domain> meeting discussion
site:pexels.com/photo <domain> meeting discussion
site:commons.wikimedia.org <domain> meeting discussion photo
```

Examples by phrase type:

```text
reach a consensus -> business meeting discussion, negotiation table, team decision, whiteboard planning
drill down into -> dashboard analytics, data analyst laptop, business intelligence screen
align on next steps -> project planning meeting, sticky notes, roadmap discussion
daily routine -> morning desk, calendar, gym routine, commute
```

When using image fallback, record image URLs and license/source notes in `source-note.md`, and store images under:

```text
source/backgrounds/
```

Default visual treatment for image fallback:

- full-screen photo background;
- crop to `720x1280` or target vertical size;
- slight blur, dark overlay, and mild desaturation so text remains readable;
- semi-transparent "glass" or paper knowledge panel;
- small source/context pill in a corner, e.g. `Source: W3C`, `Meeting scene`, or `Examples`;
- never use pure white cards for the whole video unless the user explicitly asks for a worksheet/slide style.

## Copyright And Platform Safety

- Do not make the final video a raw compilation of full third-party clips.
- Keep external clips short and transformative: add explanation, captions, examples, source labels, and commentary.
- Prefer public training/product/tutorial material over TV, film, paid-course, or music-video material.
- Keep a `source-note.md` with page URLs, clip timestamps, and the exact phrase evidence.
- If a source is risky or unclear, make a source-backed lesson but recreate the visual with cards, screen-recorded mock data, or generated B-roll.
- For photo-background fallback, keep image source URLs and license notes. Do not use random scraped images without an identifiable source or reuse terms.
- Do not strip watermarks or imply ownership of third-party footage.

## Workflow

### 1. Define The Teaching Point

Before searching, write:

```text
Target:
Meaning:
Likely domains:
User level:
Desired output:
```

For patterns, include several canonical examples. For example:

```text
Pattern: ..., saving somebody something
Meaning: result clause showing time, money, or effort saved
```

### 2. Search And Triage Sources

Use web search for current source pages when needed. For each candidate, record:

```text
Source title:
URL:
Asset URL:
Why useful:
Phrase evidence:
Timestamp or transcript line:
Downloadability:
Audio stream:
Risk:
```

Pick `2-4` sources for a one-minute explainer:

- one exact phrase proof;
- one visual example;
- one broader usage context;
- optional contrast or mistake example.

### 3. Extract Clips And Captions

Use the safest available source path:

- direct MP4 or HLS from an official page;
- page-provided VTT/SRT captions;
- `yt-dlp` only when allowed and appropriate;
- `ffmpeg -ss ... -t ...` to keep clips short.

Keep raw sources under `source/`, captions under `subs/`, and trimmed segments under `clips/`. Avoid destructive edits to raw downloads.

### Source Clip Audio Policy

Source clips are not automatically silent. Before trimming or composing, inspect each source with `ffprobe`:

```bash
ffprobe -v error -show_entries stream=index,codec_type,codec_name -of json source/input.mp4
```

Then choose the audio treatment deliberately:

- If the source clip has clear spoken English that helps the lesson, keep that original audio for a short segment and lower or pause the Chinese TTS around it. This makes the clip more memorable and useful.
- If the source clip has ambience only, keep it quietly under the Chinese voiceover when it improves realism.
- If the source clip has distracting, copyrighted, unrelated, or low-quality audio, mute it and use Chinese TTS.
- If a source clip has no audio stream, note that in `source-note.md` and optionally add very low ambience during post-production.

When preserving source audio, make it transformative: add phrase labels, captions, Chinese explanation before/after, and source attribution. Do not publish a raw clip compilation.

If no usable clip is found, switch to image fallback:

1. Search `3-6` scene images that match the phrase situation.
2. Prefer images with enough negative space for a knowledge panel.
3. Download only from sources with identifiable usage terms.
4. Save them under `source/backgrounds/`.
5. Build photo cards under `cards-photo/` and export a `*-photo-bg.mp4` variant.
6. Keep source/evidence pages separate from background image pages in `source-note.md`.

If using contextual stock video B-roll instead of exact phrase clips:

1. Download direct MP4s into `source/`.
2. Keep source page URLs, asset URLs, license URL, and audio-stream status in `source-note.md`.
3. Make the lesson transformative with narration, overlays, examples, and source/context labels.
4. If all stock clips have no audio stream, add a very low ambient bed locally so the edit does not feel dead silent between narration lines.

### 4. Write The Explanation

The teaching script should be simple and spoken:

```text
Hook: 1 sentence
Meaning: what it means in Chinese
Scene: where the source clip uses it
Breakdown: why the phrase works
Examples: 2-3 reusable examples
Memory hook: one compact way to remember it
CTA: ask for the next phrase
```

For Chinese narration, rewrite English-heavy terms for speech:

- `dashboard` -> `数据看板`
- `pivot table` -> `数据透视表`
- `transcript` -> `字幕文本`
- `demo` -> `产品演示`

### 5. Generate Voiceover

Use Chinese-native TTS for Mandarin explanation:

```bash
python3 scripts/synthesize-volcengine-tts.py \
  --text-file audio/voiceover.txt \
  --output audio/voiceover-xiaohe.mp3 \
  --api-version v3-sse \
  --resource-id seed-tts-2.0 \
  --model seed-tts-2.0-standard \
  --voice zh_female_xiaohe_uranus_bigtts \
  --emotion professional \
  --emotion-scale 4 \
  --speed 1.02 \
  --sample-rate 44100 \
  --format mp3
```

Use an external English-native TTS provider only for English example lines or when the user asks for English narration. This plugin does not bundle an English TTS key or account. For mixed Chinese-English teaching videos, prefer separate files:

```text
audio/cn-01-hook.txt          -> Doubao Chinese narration
audio/en-01-example.txt       -> external native English example
audio/cn-02-explanation.txt   -> Doubao Chinese explanation
```

Then place them deliberately on the timeline. Do not force a Mandarin TTS voice to read every English example if natural English pronunciation matters.

### 6. Build The Video

Recommended structure:

```text
0-5s       Hook card: phrase + wrong literal meaning
5-15s      Real source clip showing the phrase
15-28s     Chinese explanation card or annotated clip
28-48s     2-3 example sentences
48-60s     memory hook + CTA
```

Use local overlays for all readable Chinese/English teaching text. Do not rely on AI video models to render exact text.

For purely educational clips, ordinary `ffmpeg` composition is enough. Use `seedance-video-generation` only when there is a strong reason to recreate premium B-roll.

For landscape source clips, normalize every segment before concat:

```bash
VF='scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=24,setsar=1,format=yuv420p'
ffmpeg -y -i source/input.mp4 -ss 2 -t 10 -an -vf "$VF" \
  -c:v libx264 -preset veryfast -crf 21 clips/seg01.mp4
```

After concat, verify `sample_aspect_ratio` is `1:1` and `display_aspect_ratio` is `9:16`. Some stock clips can produce nearly-correct SAR such as `5120:5121`; fix it with `setsar=1` during overlay or final encode.

When the final output uses cards, default to background-first cards rather than plain white worksheet pages. Use source video frames, source screenshots, scene photos, or generated contextual backgrounds whenever possible. Prefer this visual hierarchy:

```text
background scene photo
  -> dark/blur/desaturate for readability
  -> semi-transparent knowledge panel
  -> one phrase, one source point, or one example per card
  -> small source/context label
```

Avoid making every frame a plain white card. It feels like a forced lesson and weakens retention. Use plain cards only for a final summary, worksheet export, or when no safe image/source frame exists. If the user says the cards feel thin or too plain, rebuild them with a real background and glass/paper panels before final delivery.

When overlaying PNG cards, never leave looped image inputs unbounded. `-loop 1 -i card.png` creates an infinite image stream, so add a global `-t <duration>` or otherwise bound every looped image; otherwise ffmpeg can run indefinitely even after the base video ends.

For card-over-video output, a safe overlay shape is:

```bash
ffmpeg -y -i clips/visual-base.mp4 \
  -loop 1 -i cards/00_hook.png \
  -loop 1 -i cards/01_structure.png \
  -filter_complex "[0:v][1:v]overlay=0:0:enable='between(t,0,10)'[v1];[v1][2:v]overlay=0:0:enable='between(t,10,20)',setsar=1,format=yuv420p[v]" \
  -map "[v]" -t 20 -an -c:v libx264 -crf 20 -movflags +faststart clips/visual-overlays.mp4
```

For mixed narration tracks, beware that `amix` defaults can make the final audio much too quiet. Use `normalize=0` plus a limiter, then verify with `volumedetect`:

```bash
amix=inputs=N:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.78
```

Aim for a short-video voiceover peak roughly between `-8dB` and `-3dB`; if the peak is around `-14dB`, the phone playback will usually feel too quiet.

### Card Rendering Guardrails

Before composing the final video, inspect at least the hook card, source-evidence card, example card, and final CTA/memory card with `view_image`.

Avoid these proven mistakes:

- Chinese titles rendered as square boxes because an English-only font was used. If any title/body text contains CJK characters, explicitly use a CJK-capable font such as `/System/Library/Fonts/STHeiti Medium.ttc` or `/System/Library/Fonts/Supplemental/Arial Unicode.ttf`.
- Long English examples cut off at the right edge. Wrap English lines by measured width or conservative character count, and increase the card block height before rendering.
- When a card contains both English and Chinese examples, use a dark semi-transparent example box. White example boxes plus white English text are easy to miss after compositing.
- Source cards too short for two-line source names. Allocate enough vertical height for the source label plus wrapped title/evidence.
- Video segment rendering scripts fail under zsh with Bash-style arrays, for example `bad substitution`. Use `bash -lc` for array loops or keep the script POSIX-compatible.

If any card has square glyphs, cropped text, overlapping boxes, or unreadable examples, fix and regenerate cards before TTS/video composition. Do not carry flawed cards into the final MP4.

After card overlay, extract representative frames from the actual video, not only the standalone PNG cards:

```bash
ffmpeg -y -ss 12 -i clips/visual-overlays.mp4 -frames:v 1 frames/t12.jpg
ffmpeg -y -ss 34 -i clips/visual-overlays.mp4 -frames:v 1 frames/t34.jpg
ffmpeg -y -ss 72 -i clips/visual-overlays.mp4 -frames:v 1 frames/t72.jpg
```

Inspect them with `view_image` to catch background/overlay contrast issues.

### 7. Verify

Always verify the final MP4:

```bash
/opt/homebrew/bin/ffprobe -v error \
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,sample_aspect_ratio,display_aspect_ratio \
  -show_entries format=duration,size \
  -of json final/video.mp4

/opt/homebrew/bin/ffmpeg -hide_banner -nostats \
  -i final/video.mp4 \
  -af volumedetect \
  -f null -
```

Pass criteria:

- vertical video, usually `720x1280`;
- `sample_aspect_ratio=1:1` and `display_aspect_ratio=9:16`;
- H.264 video + AAC audio;
- readable subtitles and example sentences;
- voiceover is loud enough for mobile, commonly peak around `-8dB` to `-3dB` and not clipped;
- no clipping, no dead-silent hard ending;
- source URLs are documented.

## Xiaohongshu Copy

Return:

```text
标题备选: 5-8
推荐标题:
正文:
标签:
首评:
```

Copy formula:

```text
今天学一个真实工作里会出现的表达：<phrase>

它不是字面意思，而是：<Chinese meaning>

真实场景里，它常出现在：<domains>

例句 1...
例句 2...
例句 3...

记忆方式：<memory hook>

想看下一个表达，评论【职场英语】。
```

## Proven Example

Reference workflow from prior successful output:

```text
outputs/content-engine/video-batches/2026-06-07-drill-down-into-teaching
outputs/content-engine/video-batches/2026-06-08-it-is-common-pattern
```

Those examples used:

- official SAP/BI training video for exact phrase evidence;
- Excel/data tutorial context;
- OpenText/product demo context;
- contextual Mixkit stock B-roll for general sentence-pattern examples;
- Doubao Chinese narration;
- ElevenLabs native English example lines;
- local cards, overlays, ffmpeg concat, and final verification.

Use it as a process reference, not as a hard-coded template.
