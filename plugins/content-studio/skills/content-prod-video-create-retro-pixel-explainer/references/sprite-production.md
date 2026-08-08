# Sprite Production and Playback

## Aseprite source

Keep one shared canvas per action. Create animation tags after frames exist, add a named `robot-anchor` slice, and store the pivot at the body center and shared ground baseline. Export a horizontal sheet and JSON with tags and slices:

```bash
aseprite -b --tag walk-upright project.aseprite \
  --sheet walk-sheet.png --data walk-sheet.json \
  --format json-array --sheet-type horizontal --list-tags --list-slices
```

The canonical library retains editable `.aseprite` projects and reproducible build scripts. Correct frames there, rebuild exports, then run `validate_sprite.py`.

## Stable walk

- Keep head, chest, pelvis, antenna base, and overall height nearly constant.
- Animate alternating leg contact and counter-swinging arms; do not lower the pelvis into a crouch.
- Keep one ground baseline. A one-pixel antialias/alpha difference is acceptable; a visible jump is not.
- Use root motion for travel. The sprite sheet only cycles the gait.

## Stable terminal operation

- Keep head, torso, hips, feet, terminal base, and canvas fixed.
- Animate arms, cursor, indicator lights, and terminal content only.
- Do not add a bounce, anticipation jump, squash, or per-frame scale.

## Remotion playback

For output FPS `F`, asset FPS `A`, and current Remotion frame `f`, select:

```text
index = floor(f * A / F) mod frameCount
```

Use the bundled `assets/remotion/PixelSprite.tsx`. Put frame PNGs under `public/pixel-assets/` and pass paths relative to `public`. Animate `rootX` and `rootY` from the scene; do not change pivot data.

## Validation thresholds

The canonical manifest defines per-action thresholds for visible center drift, visible-height range, and ground-baseline drift. Validation also requires:

- identical frame dimensions;
- transparent RGBA images;
- expected frame count and filename order;
- matching Aseprite tag, duration, canvas, and pivot metadata;
- no empty frame.

A validator cannot prove that legs alternate or direction is correct. Inspect a contact sheet and play the HTML preview after deterministic checks pass.
