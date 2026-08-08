---
name: content-prod-video-remotion-lottie-video
description: Create code-driven videos with Remotion, Lottie JSON, and optional PixiJS canvas/WebGL effects, combining React scene code, Lottie animation, AI images, AI video clips, Doubao or ElevenLabs voiceover, subtitles, BGM, cover/caption packaging, and final MP4 rendering. Use when the user asks for Remotion, Lottie 视频, PixiJS 动效, 粒子光效, 用代码做视频, 教学视频, 原理讲解视频, 自媒体视频, AI科技短视频, B站视频, TikTok-style or 小红书 short-form explainers, AI/tech hook cuts, 首屏空间感, 重点区域放大, CSS 3D 倾斜, English voiceover, programmatic video, code-driven video, animated explainer, or wants a reusable video-making workflow with local assets.
---

# Remotion Lottie Video

Use this skill to produce reusable code-driven teaching or social videos: Remotion owns timeline, layout, subtitles, audio mixing, packaging, and rendering; Lottie JSON supplies vector motion; PixiJS can supply richer canvas/WebGL 2D effects; AI image/video/TTS skills supply media assets.

## Default Output

- Format: MP4, H.264 + AAC, `+faststart` when post-processing is needed.
- Common canvas: `1080x1920`, `30fps` for vertical teaching/social videos.
- Use `720x1280`, `24fps` only when the user asks for lighter Xiaohongshu/TikTok-style drafts.
- Default Mandarin narration: `$content-prod-voice-doubao-tts-generation` using its official generic voice unless the user selects another authorized voice.
- Default English narration: use `elevenlabs-tts`; do not use macOS `say` for publishable English voiceover.
- Generated videos are picture-only; all text, subtitles, narration, BGM, and final encoding happen locally.

## Quick Start

Create a project from the bundled template:

```bash
scripts/init_project.sh /path/to/my-remotion-video
```

The template includes:

- `src/Root.tsx`: one starter `<Composition>`.
- `src/Video.tsx`: minimal Lottie + title + frame-counter demo.
- `src/components/LoadedLottie.tsx`: `staticFile()` + `delayRender/continueRender` Lottie loader.
- `public/*.json`: starter Lottie files copied from `assets/lottie/`.
- `package.json`: Remotion, React, `@remotion/lottie`, `@remotion/media`, `lottie-web`.

Render commands:

```bash
npm run dev
npm run compositions
npm run render
npx remotion still src/index.ts MyVideo out/thumb.png --frame=18
```

## Production Workflow

1. Write the video brief: target audience, core takeaway, format, duration, tone, scene list, and which assets are generated vs existing.
   - For current AI models, products, APIs, companies, pricing, or community claims, verify current primary sources and save a concise `source_note.md`.
2. Scaffold or reuse a Remotion project with `scripts/init_project.sh`.
3. Put all assets under `public/`: `audio/`, `images/`, `clips/`, `lottie/`, `bgm/`.
4. Generate narration first. For scene-based Mandarin videos, write one narration line per scene and run `<plugin-root>/bin/content-studio run content-prod-video-remotion-lottie-video tts_scenes.py -- --script scenes.txt --outdir public/audio --fps 30`. The shared runner supplies only the Skill's TTS variables from the user `.env`. For English videos, use a user-configured TTS provider, then derive subtitle timing from the final audio.
5. Use the emitted `scenes.json` as the source of truth for `<Sequence from durationInFrames>` and `<Audio>` timing. Do not hand-estimate narration durations.
6. Source visuals using `references/media-sourcing.md`: Lottie JSON, local or licensed stock images, built-in image generation, `$content-prod-video-seedance-video-generation`, or existing B-roll.
7. Compose each scene in React. Use `useCurrentFrame()`, `interpolate()`, `spring()`, `<Sequence>`, `<Img>`, `<Video>`, `<Audio>`, `<LoadedLottie>`, and optional PixiJS effect components.
8. Render locally, inspect the MP4, then fix timing/subtitles/layout in code instead of regenerating paid media.

## Short-Form AI/Tech Mode

Use this mode for TikTok-style, 小红书, B站竖版, or YouTube Shorts explainers about AI models, agents, APIs, startups, developer tools, and technical viewpoints.

For AI tool, product, workflow, and viewpoint videos, default to a visual structure of **strong first screen + spatialized product/screenshots + guided evidence zoom**. The goal is not decoration: each camera move must perform an information action such as compare, explain, locate a problem, zoom into proof, or land a conclusion. Read `references/ai-tech-social-video-craft.md` for the full social-video workflow.

When the user asks for 首屏空间感, 倾斜屏幕, 立体浏览器窗口, 重点区域放大, 截图局部放大, 鼠标导览, or CSS 3D 倾斜, read `references/spatial-screen-techniques.md` before implementing the scene.

Default deliverables:

- `voiceover.txt`: spoken script, one beat per sentence.
- `slides.json` or `scenes.json`: one concept per card/scene.
- `source_note.md`: source links, dates, and interpretation boundary.
- `cover.png`: upload cover.
- `caption.txt`: platform caption, tags, disclosure wording.
- `out/*.mp4`: H.264 + AAC, `yuv420p`, `+faststart` when post-processing.

Cut types:

- `45-60s hook cut`: default for discovery feeds and cold reach.
- `2-3min deep explainer`: use only when the user asks for depth, the topic needs education, or a hook cut already exists.

Script rules:

- The first `3-5s` must contain the thesis, not a neutral title.
- Prefer a sharp transformation: `answers -> execution`, `prompt wrapper -> delegated workflow`, `text output -> managed runtime`, `model benchmark -> finished job safely`.
- Keep one idea per card and one sentence per beat when possible.
- End with a quotable takeaway that can stand alone in the caption.

Visual rules:

- Design for phone first: large text, high contrast, stable safe margins.
- For AI/tech creator videos, prefer a screen-first opening: perspective grid or spatial stage, floating browser/product panels, and one thesis caption in the first `3-5s`.
- Avoid slide-deck stillness. Add motion every `8-12s`: keyword pop-ins, old-vs-new comparisons, arrows, node lines, progress indicators, zoom/crop changes, Lottie motion, or PixiJS particle/glow effects.
- For high-retention cuts, tighten motion cadence to every `6-10s`: camera push, crop zoom, callout change, cursor movement, panel split, or conclusion card.
- Use local Remotion text and callouts for all labels. Do not rely on generated screenshots or AI video to contain readable text.
- Keep generated footage picture-only. Add all readable text, subtitles, diagrams, source labels, and CTA cards locally in Remotion.
- Subtitles belong in a safe bottom layer unless cards, faces, or avatars occupy that area.

English voiceover rules:

- Use `elevenlabs-tts` for English narration. Keep `voiceover.txt` as the source of truth.
- Keep audio and visuals decoupled so the voice can be repaired without regenerating visuals.
- Generate subtitle timestamps from the final audio with ASR or forced alignment; correct recognition errors against `voiceover.txt`.
- If subtitle wording is shortened or regrouped after ASR, recompute cue starts from the first spoken word. Do not estimate timing from character counts.
- Avoid slow subtitle fade-ins; each cue should be readable at, or slightly before, the spoken phrase begins.
- Spot-check first-word alignment in the opening, middle, late section, and ending.

Talking-avatar overlay:

- If using HeyGen or another lip-sync host, keep the Remotion edit as the visual source of truth.
- Composite locally: main video full-screen, avatar cropped into a lower-right circle inside safe margins.
- Fix subtitles, timing, audio mix, footer text, masks, and encoding locally before spending more generation credits.

## PixiJS Effects Mode

Use PixiJS when a scene needs effects that are awkward in CSS/SVG/Lottie but still 2D: particle fields, energy streams, glowing networks, data rain, procedural backgrounds, liquid/noise surfaces, sprite bursts, cursor trails, shader-like overlays, or game-style UI motion.

Two safe integration paths:

- **Inline PixiJS component inside Remotion**: good for lightweight deterministic effects. Initialize PixiJS once, then drive positions, alpha, scale, and particle state from `useCurrentFrame()`. Prefer manual rendering over real-time ticker animation so each Remotion frame is reproducible.
- **Pre-render PixiJS clip**: use for heavy WebGL effects, thousands of particles, expensive filters, or anything that makes Remotion preview/render unstable. Render a transparent WebM or ordinary MP4 first, put it under `public/clips/`, then compose it with `<Video>`.

Rules:

- Install PixiJS only when a project needs it: `npm i pixi.js`.
- PixiJS v8 uses `const app = new Application(); await app.init({ width, height, backgroundAlpha: 0, antialias: true, preference: 'webgl', autoStart: false })`.
- Do not rely on `app.ticker` for final Remotion timing. Remotion is frame-indexed; PixiJS effects should be deterministic from `frame`, `fps`, and stable seeded values.
- Avoid `Math.random()` during render. Precompute seeded particles or derive pseudo-random values from stable indices.
- Keep PixiJS responsible for effects only. Titles, subtitles, accurate labels, source notes, and CTA text stay in React/Remotion.
- If a PixiJS effect is slow or blank in headless Chromium, render it as a clip first and verify with `ffprobe`.

Publishing prep:

- Always return the final MP4 path, `cover.png`, `caption.txt`, source/disclosure note, AI-generated content label reminder when applicable, and verification summary.
- If early platform signals are available and the topic underperforms, recut the first `5s` into a tighter hook instead of reposting the same long version.

## Core Remotion Pattern

```tsx
import {Audio} from '@remotion/media';
import {AbsoluteFill, Sequence, staticFile} from 'remotion';

<AbsoluteFill style={{backgroundColor: '#0B0F1A'}}>
  <Sequence from={0} durationInFrames={200}>
    <Audio src={staticFile('audio/scene1.mp3')} />
    <SceneOne />
  </Sequence>
  <Sequence from={200} durationInFrames={260}>
    <Audio src={staticFile('audio/scene2.mp3')} />
    <SceneTwo />
  </Sequence>
</AbsoluteFill>
```

Rules:

- In a `<Sequence>`, `useCurrentFrame()` is relative to that sequence, starting at `0`.
- Lottie JSON must be loaded as an `animationData` object, not passed as a URL string.
- Hand-written async loading must use `delayRender`, `continueRender`, and `cancelRender`; the bundled `LoadedLottie` already does this.
- Keep all Remotion packages on the same version. If installing manually, install `remotion`, `@remotion/cli`, `@remotion/lottie`, and `@remotion/media` together.

## Material Sourcing Rules

Read `references/media-sourcing.md` before generating or collecting assets.

Carry over the English Word Theater discipline:

- Prefer picture-only generated video; never ask AI video providers to render readable text, subtitles, logos, or audio.
- Add all text, captions, pronunciation cards, teaching cards, and timeline labels locally in Remotion.
- For cartoon/social learning videos, prefer cute animal or stylized characters unless the user asks for realistic humans.
- For realistic business/interview/demo scenes, choose fictional human characters and specify consistent casting early in the prompt.
- Inspect generated frames before spending time on final composition. Do not regenerate paid output just to fix subtitles, timing, audio, or card text.
- Keep provider URLs and credentials out of logs and final artifacts.

## References

- `references/api-cheatsheet.md`: Remotion + Lottie API notes and common pitfalls.
- `references/scene-patterns.md`: scene patterns, transitions, subtitles, animated backgrounds, AI diagrams, and BGM.
- `references/media-sourcing.md`: Lottie, image, video, narration, BGM, and asset-sourcing rules.
- `references/short-form-ai-tech-patterns.md`: AI/tech short-form hook formulas, 60s structure, caption pattern, and subtitle timing rules.
- `references/ai-tech-social-video-craft.md`: AI/tech creator-video workflow, hook design, scene rhythm, audio cleanup, and upload package standards.
- `references/spatial-screen-techniques.md`: CSS 3D screen tilt, perspective grid stages, focus zooms, cursor/callout timing, and common failure modes.
- `references/pixijs-effects.md`: PixiJS v8 setup, deterministic Remotion integration, and when to pre-render effects as clips.

## Verification

Always validate final output:

```bash
ffprobe -hide_banner -v error \
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -show_entries format=duration,size \
  -of json out/video.mp4

ffmpeg -hide_banner -i out/video.mp4 -af volumedetect -f null -
```

Pass criteria:

- Video stream is H.264 and the audio stream is AAC.
- Canvas and FPS match the requested format.
- If `ffprobe` reports `yuvj420p` but a platform or uploader requires strict `yuv420p`, post-process with `ffmpeg -vf scale=in_range=pc:out_range=tv,format=yuv420p -c:v libx264 -pix_fmt yuv420p -color_range tv -c:a copy -movflags +faststart`.
- Narration is aligned with visuals and subtitles.
- Subtitles and cards do not cover faces or key action.
- English videos use the final English voiceover for subtitle timing; do not ship character-count estimated subtitle timing.
- No generated provider watermark, no accidental readable text inside generated footage, and no secrets in project files.
