---
name: content-prod-video-create-whiteboard-explainer
description: Create clean hand-drawn whiteboard explainer videos from knowledge, business, product, AI, process, comparison, or educational topics using spoken-first scripting, drawable propositions, region-mask reveals, a synchronized real hand marker, Remotion, timed subtitles, covers, and export QA. Use for 白板视频、白板动画、手绘讲解、真人手绘制、line-art reveal、arrow-led teaching、知识科普、概念解释、流程说明，or repairing pen drift, misaligned arrows, crowded scenes, late subtitles, or weak narrative structure.
---

# Create Whiteboard Explainer

Build a visual explanation, not a decorated slide deck. Make each scene express one claim that remains understandable with narration muted.

## Workflow

1. Lock the topic, audience, learning or communication goal, platform, aspect ratio, duration, language, and production directory. Default to Chinese, `16:9`, 60–120 seconds, `1920x1080`, 30 fps. Use `9:16` only for an explicitly vertical social deliverable.
2. Write the spoken script before drawing. Use the sequence `hook → visible problem → mental model → choices or mechanism → decision → closing action`. Keep sentences conversational and attach one visual proposition to every paragraph. Read [references/story-grammar.md](references/story-grammar.md).
3. Create a visible preproduction gate before TTS or a full render: video brief, voiceover draft, scene plan, and at least three representative keyframes. Do not stop at text planning when the user asks to see the effect.
4. Initialize a standalone Remotion production without overwriting existing work:

   ```bash
   python3 scripts/init_whiteboard_video.py \
     /absolute/path/to/production \
     --topic "为什么团队需要共享知识库" \
     --audience "企业管理者和知识工作者" \
     --goal "理解共享知识库的价值并知道如何选型" \
     --aspect 16:9 --duration 100
   ```

   The generated folder includes a public-registry `package-lock.json`, pinned Remotion dependencies, scripts, a synchronized transparent real-hand marker PNG, and a runnable region-reveal example. Run `npm ci`, then `npm run studio` inside the production.

5. Fill `preproduction/whiteboard-plan.json` and `scenes.json`. Use one claim, one visual metaphor, and at most one relationship diagram per scene. Use [references/visual-system.md](references/visual-system.md) for composition and animation rules.
6. Generate or select animation-friendly assets: pure white or transparent background, charcoal line art, no embedded text, no watermark, and separated subjects. Copy chosen assets into `public/whiteboard-assets/`; never depend on generated-image temporary paths. Read [references/asset-production.md](references/asset-production.md).
7. Build the video in Remotion. Use `src/components/WhiteboardPrimitives.tsx` created by the initializer. Prefer region-mask reveals for generated raster line art. Use SVG stroke tracing only when exact path drawing is an explicit requirement. Read [references/remotion-implementation.md](references/remotion-implementation.md).
8. Bind the bundled real-hand marker tip `(114, 1098)` to the active reveal boundary in the same scene coordinate system. Keep titles, diagrams, captions, subtitles, and source notes in separate safe zones.
9. Generate narration only after keyframes are accepted. Use `$content-prod-voice-doubao-tts-generation` with an official voice or another voice the user is authorized to use. Derive subtitle timestamps from the final mastered audio and realign regrouped cues to the first spoken word. Read [references/audio-and-subtitles.md](references/audio-and-subtitles.md).
10. Render and verify. Inspect at least eight frames, including every important reveal midpoint. Follow [references/qa-and-delivery.md](references/qa-and-delivery.md), then run `ffprobe` and a full decode check before delivery.

Read [references/production-playbook.md](references/production-playbook.md) when taking a topic through the complete brief-to-video workflow.

## Existing Production Repair

When the request starts from an existing hand-drawn or whiteboard video, preserve its approved narration and art direction unless the user asks for a redesign. Diagnose the first failing layer—story, layout, coordinate system, reveal geometry, marker anchor, arrows, subtitles, or export—then patch the source composition rather than rendered output. Read [references/repair-existing-video.md](references/repair-existing-video.md) before editing.

## Engine Routing

- Use Remotion for whiteboard drawing, masks, marker motion, labels, subtitles, covers, and final assembly.
- Use Godot only if a persistent spatial world or character performance carries the explanation. Composite the resulting clip in Remotion.
- Do not use presentation-slide transitions as a substitute for drawing logic.

## Hard Rules

- Use pure white `#FFFFFF` by default, charcoal line work, and no more than three semantic accent colors per scene.
- Keep all meaningful elements inside an 80 px safe margin at 1920×1080.
- Reserve title `y=50–190`, diagram `y=210–820`, subtitles `y=900–1030` in 16:9.
- Keep one global coordinate system for major scene elements. Never pass global coordinates into a nested transformed panel.
- Start arrows outside the source boundary and stop outside the target boundary. Keep 36 px from labels and 48 px between unrelated groups.
- Never move the hand independently from the visible drawing boundary.
- Use the bundled transparent real-hand marker by default. Never replace it with `hand-marker.svg`, a thin pen icon, cursor, fountain pen, or stylus.
- Use `assets/hand-marker.png` as the only canonical bundled hand asset and `assets/hand-marker.json` for its dimensions, SHA-256, tip anchor, and mirror contract. Set `facing="left"` on `HandMarker` for deterministic mirroring instead of adding another bitmap.
- Keep the real hand large enough that viewers can recognize the broad marker barrel and felt tip. If it overlaps content, mirror or relayout the scene instead of shrinking it into a pen-like silhouette.
- Pause after every major reveal; comprehension is more important than continuous motion.
- Do not place explanatory cards behind subtitles or progress indicators.
- Do not claim a product capability in a comparison without a source or clearly label it as positioning.
- Keep shared packages free of API keys, cloned-voice credentials, private source material, generated narration, `node_modules`, and rendered videos.

## Delivery Gate

- `video_brief.md`, `voiceover.txt`, `scenes.json`, and `source_note.md` exist.
- Three preproduction keyframes were reviewed before final narration/render.
- At least eight final or near-final frames were inspected at output size.
- Marker-tip alignment, arrow endpoints, text fit, subtitle timing, and safe areas pass.
- Final video is H.264, `yuv420p`, 30 fps; audio is AAC when narration is expected.
- `ffmpeg -v error -i final.mp4 -f null -` exits successfully.
