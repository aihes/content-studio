# Presenter Specification

## Production Baseline

The v1 presenter is a low-saturation retro-futurist robot framed as a circular selfie bubble. It is a secondary teaching presence: the lesson remains primary, while the robot adds continuity and a human-like sense of accompaniment.

Use the machine-readable values in `assets/presenter-manifest.json` as the source of truth.

### Default 1280 x 720 Layout

- Circle: 304 x 304 px.
- Position: 42 px from the right and 42 px from the bottom.
- Border: 5 px warm gray-white `#D9E0DC`.
- Background: slate blue-gray studio gradient with a soft upper-left key light and a restrained contact shadow.
- Robot content box: 318 x 318 px, offset `-17 px` left and `-31 px` top relative to the circle.
- Mouth overlay: centered at `53.35%` x and `60.5%` y inside the robot content box, 84 x 45 px at the default size.
- Mouth stroke: `#63ECF5`, 6 px, square cap, round join, with a restrained cyan glow.

Scale all pixel values by `size / 304`. Do not independently scale the mouth after changing the bubble size.

## Fixed-Layer Model

The character base is `assets/robot-base-clean.png`, a 418 x 418 RGBA image. It must remain unchanged for the entire presenter shot.

The only animated layer is the SVG mouth path. The nine supported Rhubarb values are defined in `assets/mouth-shapes.json`:

- `X`: neutral/rest.
- `A-H`: phonetic mouth approximations selected by Rhubarb.

Do not add head bob, breathing, eye flicker, root translation, scale pulsing, or per-cue image replacement by default. If a deliberate gesture is later introduced, it must be a separate reviewed layer and must not alter lip-sync stability.

## Replacing the Robot

Accept a replacement only when it is a single stable transparent image with a clear face and an unobstructed mouth region.

1. Measure the replacement image and identify its mouth center relative to the component's avatar content box.
2. Pass a custom `avatarSrc` and `mouthAnchor` to `RobotCirclePresenter`.
3. Render at least three different mouth cues.
4. Compare the frames outside the mouth rectangle. Reject any replacement that moves the head, antenna, eyes, neck, or shoulders.
5. Add a versioned manifest entry before making the replacement a default.

## Prohibited Pattern

Do not use a grid of complete AI-generated character frames as speech animation. The rejected nine-cell experiment produced up to 27 px horizontal and 45 px vertical character drift. Cropping or fixed CSS anchors cannot repair internal content movement; the correct fix is a single character base plus an independent mouth layer.
