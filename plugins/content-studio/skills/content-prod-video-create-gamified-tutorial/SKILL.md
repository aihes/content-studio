---
name: content-prod-video-create-gamified-tutorial
description: Create complete game-based teaching videos from knowledge, concepts, or tutorials using characters, combat, progression, visual effects, narration, sound, and a bundled CC0 starter pack. Use when the user asks for a gamified tutorial, wants to explain a concept through monsters, levels, quests, rewards, or immersive game visuals, or asks for several asset-backed visual directions before production.
---

# Create Gamified Tutorial

Create a teaching experience that behaves like a game and renders as a video. Use mature assets first, make every action explain the lesson, and enforce the approval gate before expensive production.

## Non-Negotiable Gate

Work in two phases. Never start formal TTS, long Godot/Blender renders, or the final MP4 while `approval_status` is `pending`.

If platform or aspect ratio is missing, ask whether the user wants horizontal or vertical before creating preproduction files. Do not silently choose.

## Phase 1: Preproduction

1. Confirm topic, audience, learning objective, platform, aspect ratio, duration, and language.
2. Map the lesson to playable meaning:
   - concept -> skill
   - misconception -> monster
   - evidence -> equipment
   - reasoning -> exploration
   - risk -> debuff
   - difficult idea -> boss
   - conclusion -> completion reward
3. Read [knowledge-to-game-design.md](references/knowledge-to-game-design.md) and [visual-routing.md](references/visual-routing.md).
   Use `scripts/recommend_routes.py TOPIC` as a deterministic starting point, then adapt the routes to the lesson.
4. Verify and inspect the bundled starter pack with `scripts/manage_assets.py verify` and `scripts/manage_assets.py list`. Prefer its licensed assets; use `--asset-library` only for a user-owned manifest-backed replacement, and use AI only to fill specific gaps. Read [asset-sourcing.md](references/asset-sourcing.md).
5. Produce exactly three materially different options. Each must include:
   - thesis and content outline
   - game loop and narrative structure
   - world, character, enemy, UI, VFX, and audio direction
   - sourced asset board with license/provenance
   - at least three actual keyframe images
   - complexity, strengths, weaknesses, and recommendation rationale
6. Create the project with `scripts/init_project.py`, then populate:
   - `preproduction/brief.json`
   - `preproduction/content-outline.md`
   - `preproduction/voiceover-draft.txt`
   - `preproduction/concept-options.json`
   - `preproduction/asset-manifest.json`
   - `preproduction/boards/`
7. Run `scripts/validate_preproduction.py PROJECT_DIR`.
8. Present the three options and stop with `approval_status: pending`.

Do not describe placeholder images as keyframes. A keyframe must be a real local image that represents the proposed scene.

## Approval

After explicit user confirmation, create `approval.json` at the project root. Record the selected concept ID, aspect ratio, duration, language, approval timestamp, and any requested changes. Treat this file as the frozen production baseline.

Run:

```bash
python scripts/validate_preproduction.py PROJECT_DIR --require-approval
```

Do not proceed if validation fails.

## Phase 2: Production

Read [production-pipeline.md](references/production-pipeline.md), then route work by visual form. The bundled starter route is Godot; Blender is optional and only needed when the selected concept requires a cinematic 3D pipeline:

- Godot: pixel art, platformers, top-down combat, dungeons, and isometric maps.
- Blender: Knowledge Arena, low-poly worlds, characters, cinematic spaces, and realistic 3D.
- Remotion: timeline, subtitles, Lottie, compositing, camera emphasis, and final assembly.
- Chinese narration: `$content-prod-voice-doubao-tts-generation` with an official voice or another voice the user is authorized to use.
- English narration: a user-configured TTS provider the user is authorized to use.
- FFmpeg/ffprobe: encode, mix, normalize, inspect, and package.

Before adapting the starter scene, run `scripts/render_starter_sample.py PROJECT_DIR --output-dir PROJECT_DIR/qa/starter-sample`. It imports the bundled GLBs in Godot, renders a short H.264/AAC proof using the character, room, HUD, particle frames, and confirmation sound, extracts a representative frame, and returns probe results as JSON.

For an optional user-owned macOS render host, set `CONTENT_STUDIO_RENDER_HOST` and check it with `scripts/check_mac_mini.py`. The public Skill bundles only the CC0 starter pack and has no built-in host or private asset library.

Every scene must remain meaningfully alive. Character movement, attacks, enemies, particles, camera motion, UI, and sound must express the current idea. Do not make slides with a game skin. Keep on-screen text short and let action carry the explanation.

Default project root:

```text
outputs/content-studio/content-prod-video-create-gamified-tutorial/<slug>/
```

Required delivery:

- `final.mp4`
- `cover.png`
- `voiceover.txt`
- `scenes.json`
- `asset-manifest.json`
- `source-note.md`
- `source/godot/`, `source/blender/`, and `source/remotion/` as applicable
- `qa/contact-sheet.png` and representative keyframes

Run `scripts/validate_delivery.py PROJECT_DIR` before reporting completion.

## Publishing Boundary

This skill does not publish. Delegate YouTube, Bilibili, X, or other platform publishing to the corresponding publisher skill after delivery passes validation.

## Quick Commands

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-create-gamified-tutorial init_project.py -- \
  "复利为什么后期增长更快" \
  --slug compound-interest --platform youtube --aspect 16:9 \
  --duration 90 --language zh --audience "投资初学者" \
  --learning-goal "理解指数增长与时间的关系"

<plugin-root>/bin/content-studio run content-prod-video-create-gamified-tutorial validate_preproduction.py -- PROJECT_DIR
<plugin-root>/bin/content-studio run content-prod-video-create-gamified-tutorial validate_delivery.py -- PROJECT_DIR
<plugin-root>/bin/content-studio run content-prod-video-create-gamified-tutorial manage_assets.py -- verify
<plugin-root>/bin/content-studio run content-prod-video-create-gamified-tutorial render_starter_sample.py -- PROJECT_DIR --output-dir PROJECT_DIR/qa/starter-sample
```
