---
name: content-prod-video-create-retro-pixel-explainer
description: Create low-saturation retro-pixel explainer videos about knowledge, AI, programming, system architecture, product history, or safety using the bundled Agent Workshop robot and production prop library. Use when Codex is asked to make, storyboard, improve, or validate a 复古像素风、像素机器人、游戏化知识讲解、Agent Workshop、sprite-based Remotion or Godot video, or when a robot sprite walks, flips, drifts, flashes, or renders blurry.
---

# Create Retro Pixel Explainer

Use the local Agent Workshop Pixel Style as a teaching system, not as decoration. Make the world rules and character actions demonstrate the lesson.

## Workflow

1. Confirm topic, audience, learning goal, aspect ratio, narration language, and target production directory. Default to `16:9`, Chinese, and Remotion when the user has already specified the topic.
2. Read [references/scene-grammar.md](references/scene-grammar.md) and map each knowledge action to a visible rule, state change, consequence, or reward. If the request needs three unrelated concept directions and an approval gate, use `$content-prod-video-create-gamified-tutorial` first, then return here for the selected pixel direction.
3. Run `python scripts/manage_assets.py verify`, read [references/asset-catalog.md](references/asset-catalog.md), then select from the bundled production-only manifest. Pass `--asset-library` only for a user-owned compatible replacement.
4. Initialize missing production files without overwriting existing work:

   ```bash
   python scripts/init_pixel_video.py /absolute/path/to/production \
     --topic "RAG 工作流" --audience "AI 初学者" \
     --learning-goal "理解检索、注入上下文和生成的闭环" --aspect 16:9
   ```

5. Fill `preproduction/pixel-style-plan.json` with one knowledge action per scene. The initializer stages the verified production pack under `public/pixel-assets/` and records selected IDs; never reference an external library directly from `staticFile()`.
6. Read [references/style-system.md](references/style-system.md) and [references/sprite-production.md](references/sprite-production.md). Use the generated `src/components/PixelSprite.tsx` for deterministic Remotion playback.
7. Validate every selected character animation before rendering:

   ```bash
   python scripts/validate_sprite.py --asset-id agent-robot-walk-upright-v4
   python scripts/validate_sprite.py --asset-id agent-robot-terminal-stable-v4
   ```

8. Generate a local review page when selecting or changing assets:

   ```bash
   python scripts/build_asset_preview.py --output reports/retro-pixel-assets/index.html
   ```

9. Render representative frames before the full video. Check direction, feet, body height, pixel sharpness, text contrast, safe areas, and whether the action still explains the idea without narration.

   For a deterministic asset-consumption smoke test, run:

   ```bash
   python scripts/render_asset_sample.py /absolute/path/to/production \
     --output-dir /absolute/path/to/production/qa/asset-sample
   ```

   It renders a short H.264 proof from all eight staged walk frames plus one runtime prop and one story prop, extracts a representative frame, and returns ffprobe results as JSON. It is a pack verification artifact, not the final Remotion composition.

## Engine Routing

- Use Remotion for sprite frame playback, root movement, camera emphasis, subtitles, labels, HUD, audio, and final assembly.
- Use Godot only when a persistent world, collision, spatial exploration, parallax, or continuous character interaction carries the explanation. Render the world as a clip and add the information layer in Remotion.
- Use Aseprite for frame correction, tags, pivots, palettes, and sprite-sheet exports. Do not use Aseprite timing as the final video clock.

## Hard Rules

- Drive all animation from `useCurrentFrame()`; never use CSS animation, transitions, timers, or a separate ticker.
- Move the sprite's root container. Keep every animation frame fixed to one pivot and baseline.
- Change facing direction only for an intentional turn. Never alternate `scaleX()` by frame.
- Use integer positions and integer scale with `imageRendering: "pixelated"`.
- Default to walk `4 FPS`, terminal/idle `2 FPS`, and awakened `3 FPS`.
- Keep information text in Remotion, outside raster sprites, with strong contrast and generous safe areas.
- Use charcoal, warm gray, slate blue, and small cyan indicators. Reserve muted red for risks. Do not use large neon fields or decorative flashing.
- Preserve the production asset manifest and MIT provenance metadata. Do not add legacy or preview-only assets to the public pack.

## Delivery Check

- Sprite validation passes for every selected animation.
- At least three representative frames have been inspected at full output size.
- The main message is readable in under one second and is visually brighter than decoration.
- No crouching walk, vertical terminal jump, per-frame direction flip, anchor drift, fractional pixel scaling, or unexplained motion remains.
- `ffprobe` confirms the final dimensions, FPS, video codec, and audio stream when audio is expected.
