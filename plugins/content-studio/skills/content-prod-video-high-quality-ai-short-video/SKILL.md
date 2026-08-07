---
name: content-prod-video-high-quality-ai-short-video
description: Orchestrate evidence-led, high-quality Chinese AI and Agent short videos from public community-video hotspot discovery through topic scoring, source verification, spoken-first scripting, shot design, whiteboard or UI-evidence production, Gemini 2.5 Pro review, technical QA, covers, and platform publish packages. Use when asked to 基于最近 AI 热门视频做内容、从 YouTube/B站/抖音/小红书社区热点找选题并制作、按照这种白板加真实证据的风格复刻、制作并审片、生成 B 站/抖音/小红书/YouTube 发布包，or manage an end-to-end short-video production rather than a simple edit or isolated asset.
---

# High-Quality AI Short Video

Run an evidence-led production pipeline. Treat the whiteboard as the explanation layer and real sources, interfaces, experiments, or demonstrations as the proof layer.

## Start the production

Lock the topic or discovery scope, target audience, platform, duration, visual direction, and whether the user explicitly requested upload. Default to:

- Chinese AI/Agent practitioners
- 45–90 seconds
- `1080x1920`, 30 fps
- whiteboard explanation plus real evidence
- publish package only, without upload

Initialize a production:

```bash
python3 scripts/init_ai_short_video.py \
  /absolute/path/to/production \
  --topic "待验证的 AI 主题" \
  --audience "中文 AI 与 Agent 实践者" \
  --platform bilibili \
  --duration 60
```

The initializer never overwrites a non-empty directory unless `--allow-existing` is supplied, and even then it only creates missing files.

## Run the gates in order

### 1. Discover and qualify the topic

Use public community videos on YouTube, Bilibili, Douyin, Xiaohongshu, TikTok, or other relevant creator platforms as the default discovery surface. Do not use private chat groups or `topic-discovery` for hotspot discovery.

Record the source video URL, creator, platform, publish date, visible engagement when available, topic, hook, format, and reusable audience tension. Treat engagement as an attention signal only. For claims that may have changed, verify against current primary sources. Do not treat a creator opinion, repost, view count, or platform summary as proof by itself.

Score audience value, conflict strength, evidence quality, visual potential, and timeliness from 1–5. Continue only when the total is at least 20/25 and evidence quality is at least 4/5. Record the result in `topic-brief.md` and `production.json`.

Read [references/community-video-radar.md](references/community-video-radar.md) before qualifying a discovered topic.
Read [references/topic-scorecard.md](references/topic-scorecard.md) before accepting or rejecting a topic.

### 2. Build the evidence contract

Write `evidence-map.md` before the final voiceover. Classify every substantive claim as:

- fact
- inference
- demonstration
- visual analogy

Attach a primary source, local artifact, observable demonstration, or explicit non-factual label. Label illustrative numbers and scenarios on screen; never let a headline-like number appear statistical when it is not.

Read [references/story-evidence-grammar.md](references/story-evidence-grammar.md) for the claim and pacing rules.

### 3. Pass preproduction

Keep one core proposition. Create:

- `voiceover.txt`
- `shot-plan.md`
- at least three representative images in `preproduction/keyframes/`

Put the object and conflict or result inside the first three seconds. Show the first real proof by eight seconds. Add a new evidence or reasoning beat every five to eight seconds.

Do not generate final narration or a full render until the brief, evidence map, script, shot plan, and keyframes have been reviewed. Set `qualityGates.preproductionApproved` only after that review.

Validate:

```bash
python3 scripts/validate_production.py \
  /absolute/path/to/production --stage preproduction
```

### 4. Route the visual engine

- Use `whiteboard-explainer-video` for concepts, mental models, comparisons, and process explanations.
- Use Remotion annotations over real UI or footage when product behavior or an experiment is the evidence.
- Use Godot only when a persistent spatial world, simulation, or character performance carries the explanation. Composite the result in Remotion.
- Use `doubao-tts-generation` only with a voice configured and authorized on the current machine.

Do not duplicate the whiteboard primitives in this Skill. Reuse the installed whiteboard Skill and keep the source UI or footage visible when it proves the claim.

### 5. Produce the delivery set

Use the final narration to derive subtitle timings. Produce:

- final H.264/AAC video
- final SRT subtitles
- vertical cover
- independent 4:3 cover layout
- title, description, tags, disclosure, and platform package

Keep source notes and statistical caveats readable. Do not copy API keys, model credentials, cloned-voice identifiers, private messages, generated narration, source footage, `node_modules`, or rendered video into the Skill package.

### 6. Pass technical and editorial QA

Inspect at least eight distributed frames from the encoded final video. Run `ffprobe` and a full `ffmpeg` decode. Then use `aidp-video-recognition` with `gemini-2.5-pro` twice:

1. First pass: identify blocking issues and concrete fixes.
2. Final pass: review the revised MP4 independently and return the structured scores.

Require hook, credibility, information density, mobile readability, and visual finish to be at least 8/10, with the exact verdict `通过`. Read [references/quality-gates.md](references/quality-gates.md) for commands, review JSON, and acceptance rules.

Validate:

```bash
python3 scripts/validate_production.py \
  /absolute/path/to/production --stage delivery
```

### 7. Package or publish

Read [references/platform-packages.md](references/platform-packages.md) when creating platform metadata. Generate the package by default. Set `workflow.publishRequested` to `true` only when the user explicitly requests an upload.

Do not upload because the video merely passed review. When upload is requested and delivery QA passes, call the corresponding installed publisher Skill and record the returned platform ID or URL in the handoff.

Before upload:

```bash
python3 scripts/validate_production.py \
  /absolute/path/to/production --stage publish
```

## Production contract

Use `production.json` as the machine-readable state and the Markdown files as human-review surfaces. Never mark a gate complete based only on a planned action.

The standard artifacts are:

```text
topic-brief.md
evidence-map.md
voiceover.txt
shot-plan.md
production.json
preproduction/keyframes/
subtitles/final/
out/final.mp4
out/cover-vertical.png
out/cover-4x3.png
qa/encoded-frames/
qa/verification.md
review/gemini-first-pass.json
review/gemini-final.json
publish/publish-package.md
```

For an older whiteboard production, run the validator with `--compat`. It maps legacy artifact paths but does not waive missing evidence or quality gates.

## Hard rules

- Do not continue past a failed gate.
- Do not invent heat, view counts, sources, product capabilities, experiment outcomes, or impact.
- Do not use a visual analogy as proof.
- Do not optimize the hook by hiding a necessary caveat.
- Do not make a slide deck with decorative motion; every scene must express a visible proposition.
- Do not publish without explicit user intent.
