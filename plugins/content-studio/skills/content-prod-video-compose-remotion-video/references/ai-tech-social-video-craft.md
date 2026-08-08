# AI/Tech Social Video Craft

Use this reference when making AI tool, AI product, agent workflow, coding-agent, model-review, or tech-opinion videos for B站, 小红书, TikTok-style feeds, or YouTube Shorts. The goal is retention and understanding, not a static slide deck.

## Core Principle

Every visual move must serve an information action:

- **Hook**: make the viewer understand why this matters now.
- **Compare**: show before/after, old/new, no-skill/with-skill, manual/agentic.
- **Explain**: reveal the mechanism behind the outcome.
- **Locate**: point to the exact UI, code, metric, or artifact being discussed.
- **Zoom Evidence**: enlarge the proof so it can be read on a phone.
- **Conclude**: land one reusable sentence the viewer can remember.

If a motion does not help one of these actions, remove it or reduce it.

## Output Package

For a publishable AI/tech video, produce a complete folder rather than only an MP4:

- `voiceover.txt`: final spoken script, one beat per sentence.
- `scenes.json` or `slides.json`: timing source of truth, one scene per idea.
- `source_note.md`: source links, dates, screenshots, and interpretation boundary.
- `cover.png`: platform cover.
- `caption.txt`: platform caption, tags, and AI-generated content disclosure when applicable.
- `out/*.mp4`: verified H.264 + AAC render.

## Workflow

1. Define the viewer promise in one sentence: what will they understand or be able to do after watching?
2. Write the first `3-5s` as a claim, contradiction, or transformation; avoid neutral title-card openings.
3. Split narration into one spoken beat per scene. For Mandarin, prefer `$content-prod-voice-doubao-tts-generation`; for English, use a user-configured authorized TTS provider.
4. Decide the visual role of each beat: comparison, evidence zoom, mechanism map, step walkthrough, audit checklist, or conclusion card.
5. Build the Remotion timeline from final audio or `scenes.json`; do not hand-estimate durations.
6. Use screen-first scenes for AI tools: screenshots, browser windows, product UI, code panes, tables, prompts, and outputs.
7. Render representative frames or a draft MP4, inspect phone readability, then fix timing/layout in code.
8. Export final MP4, cover, caption, and source note together.

## Visual Rhythm Defaults

- First `0-8s`: strong first screen with visible motion and the thesis already clear.
- Every `6-10s`: introduce a visible information-layer change, such as a camera push, crop zoom, split view, callout, cursor movement, or conclusion card.
- Prefer crop, zoom, highlight, cursor, and side-by-side comparison over decorative particle motion.
- Keep UI screenshots large enough to read on a phone. If text is too small, zoom the exact region or replace it with local Remotion labels.
- Avoid static PPT rhythm, excessive body text, decorative AI gradients, and generic floating cards unless the video is explicitly critiquing those patterns.

## High-Retention Scene Types

### Spatial First Screen

Use a black or restrained stage, perspective grid, floating product/browser screenshots, and one thesis caption. This is useful when the video starts with a concept such as "AI taste is not decoration" or "agents changed the website business model."

### Old vs New Comparison

Show two tilted or stacked panels. Dim the old/baseline state and bring the improved state forward with depth, border, and contrast. Keep the comparison label short.

### Evidence Zoom

Place a screenshot inside an `overflow: hidden` crop container, animate `scale + translate` toward the relevant region, then add a cursor, outline, or callout. The narration should name what the zoom is proving.

### Mechanism Diagram

Use nodes and arrows only when relationships become clearer. Avoid relationship lines that float without semantic labels. Each arrow should have a verb such as "routes", "verifies", "renders", or "publishes".

### Checklist / Operating System

For tutorials, show rows entering or toggling on: brief, constraints, source, draft, render, verify, publish. This makes the workflow feel executable instead of inspirational.

### Closing Quotable Card

End with one sentence the audience can reuse. Do not end with a generic "follow for more" card unless the user asks for it.

## Regression Commands

```bash
cd /absolute/path/to/remotion-project
npx remotion compositions src/index.ts
npx remotion render src/index.ts SpatialIntroDemo out/spatial-intro-demo.mp4 --codec=h264 --pixel-format=yuv420p
ffprobe -hide_banner -v error -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels -show_entries format=duration,size -of json out/spatial-intro-demo.mp4
```

If `ffprobe` reports `pix_fmt: yuvj420p` from the Remotion render and a platform requires strict `yuv420p`, create a publish copy:

```bash
ffmpeg -hide_banner -y -i out/spatial-intro-demo.mp4 -vf scale=in_range=pc:out_range=tv,format=yuv420p -c:v libx264 -pix_fmt yuv420p -color_range tv -c:a copy -movflags +faststart out/spatial-intro-demo-yuv420p.mp4
```

## Audio And Subtitle Craft

- Generate or repair narration before final timeline polish.
- For energetic Mandarin narration, shorten sentences and add natural paragraph breaks before changing voices.
- Keep the TTS content and subtitle text aligned unless there is a deliberate shorter subtitle rewrite; when rewriting subtitles, re-time them from final audio.
- Clean noisy audio before final render when needed, but avoid over-processing that makes speech metallic.
- Subtitles should appear at or slightly before the spoken phrase. Avoid slow fades for dense educational content.

## Acceptance Checklist

- The first frame communicates the topic and visual world immediately.
- The first `3-5s` contain a thesis, contradiction, or transformation.
- No scene is static for more than `8-10s`.
- Every motion has a purpose: compare, explain, locate, zoom evidence, or conclude.
- UI text is readable on a phone, or the relevant region is zoomed.
- Subtitles do not overlap key UI, faces, buttons, or evidence screenshots.
- Generated footage is picture-only; all readable labels, diagrams, captions, and source notes are local Remotion layers.
- The final package includes MP4, cover, caption, and source note.
