---
name: tiktok-video-generator
description: Create, improve, package, or prepare TikTok-style short videos, especially AI and tech explainers about AI models, agents, APIs, startups, developer tools, or technical viewpoints. Use when the user asks for a TikTok video, short-form explainer, hook cut, deep explainer cut, caption, cover, voiceover, upload-ready MP4, or advice to make a technical video more engaging.
---

# TikTok Video Generator

## Overview

Use this skill to turn an AI/tech idea into a TikTok-ready video package: script, voiceover plan, visual structure, caption, cover, final MP4, and verification notes. The default is an upload-ready package; actual TikTok posting is an optional Chrome/TikTok Studio handoff after the package is ready.

For detailed hook formulas, pacing rules, and examples, read `references/ai-tech-explainer-patterns.md`.

## Default Strategy

1. Start with source truth.
   - For current AI models, products, APIs, companies, pricing, or community claims, verify from current primary sources before scripting.
   - Save a concise `source_note.md` with links and the interpretation boundary.
2. Pick the cut type.
   - Default for abstract AI/tech topics: create a `45-60s` hook/discovery cut first.
   - Create a `2-3min` deep explainer only when the user asks for depth or as a companion asset.
3. Write the package.
   - `voiceover.txt`: spoken script.
   - `slides.json` or equivalent scene plan: one concept per card/scene.
   - `caption.txt`: TikTok caption, tags, and disclosure wording.
   - `source_note.md`: source links and caveats.
4. Produce and verify the video.
   - Target `1080x1920`, H.264 MP4, AAC audio, `+faststart`.
   - Generate a `cover.png`.
   - Verify with `ffprobe`, an ffmpeg decode pass, and audio level checks.
5. Report the upload-ready path and the publishing checklist.

## Script Rules

- The first 3-5 seconds must contain the thesis, not a neutral title.
- Prefer strong, specific claims over documentation-style summaries.
- Use sharp transformations such as:
  - `answers -> execution`
  - `prompt wrapper -> delegated workflow`
  - `text output -> managed runtime`
  - `which model answered best -> which system finished the job safely`
- Keep one idea per card and one sentence per beat when possible.
- End with a quotable takeaway that can stand alone in the caption.

## Visual Rules

- Design for a phone screen first: large text, high contrast, and stable safe margins.
- Avoid a static slide-deck feel. Add motion or apparent motion every 8-12 seconds:
  - keyword pop-ins;
  - old-vs-new comparisons;
  - arrows moving from one concept to the next;
  - node, graph, or tool-call lines;
  - progress indicators;
  - quick zoom, crop, or layout changes.
- For visual assets, use project-appropriate generated images only when they improve retention; otherwise use clean information-card graphics.
- Keep each card focused on one concept and avoid dense paragraphs.

## Audio Rules

- English narration: prefer a team-approved external English TTS provider over macOS `say`.
- Mandarin narration: prefer Chinese-native TTS such as Qwen/CosyVoice when available; do not default to ElevenLabs for Mandarin.
- Keep voiceover and visuals decoupled so audio can be repaired without regenerating visual assets.
- Normalize the final mix for phone playback and verify with `volumedetect` or equivalent.

## Publishing Prep

Always include:

- final MP4 path;
- `cover.png`;
- `caption.txt`;
- source/disclosure note;
- AI-generated content label reminder when applicable;
- verification summary.

If the user asks to publish:

- Use the separate Chrome/TikTok Studio browser workflow.
- Confirm the video is public, not private-only.
- Turn on the AI-generated content label when applicable.
- Return the final TikTok URL after opening it successfully.

## Iteration Rule

After publishing, use available early signals to improve the next cut: views, likes, comments, and completion/retention if available. If a valuable topic underperforms, recut the first 5 seconds and produce a tighter `45-60s` hook version rather than reposting the same long video.
