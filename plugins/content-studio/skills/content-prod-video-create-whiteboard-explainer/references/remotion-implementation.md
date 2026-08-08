# Remotion Implementation

## Start the Portable Project

The initializer creates a standalone project:

```bash
cd /absolute/path/to/production
npm ci
npm run typecheck
npm run studio
```

Use `npm run still` for the default review frame and `npm run render` for delivery.

## Deterministic Timing

Drive every reveal, hand position, label, subtitle, and camera change from `useCurrentFrame()` and `useVideoConfig()`. Do not use CSS animations, transitions, timers, or browser clocks.

The generated starter demonstrates the core relationship:

```tsx
const region: RevealRegion = {
  id: 'claim',
  x: 240,
  y: 260,
  width: 1200,
  height: 480,
  start: 45,
  duration: 120,
  direction: 'leftRight',
};

const tip = markerTipForRegion(frame, region);

<RevealedRegion
  frame={frame}
  region={region}
  source="whiteboard-assets/claim.svg"
  sourceWidth={1600}
  sourceHeight={600}
  sourceX={160}
  sourceY={220}
/>
<HandMarker
  tipX={tip.x}
  tipY={tip.y}
  sourceTipX={44}
  sourceTipY={36}
/>
```

Keep the source image and reveal region in the same scene coordinate system. `sourceX` and `sourceY` describe the displayed asset position on the composition canvas.

## Geometry-Anchored Arrows

Represent important elements as explicit boxes and derive arrow endpoints from their boundaries:

```ts
type Box = {x: number; y: number; width: number; height: number};

const rightAnchor = (box: Box, gap = 18) => ({
  x: box.x + box.width + gap,
  y: box.y + box.height / 2,
});

const leftAnchor = (box: Box, gap = 18) => ({
  x: box.x - gap,
  y: box.y + box.height / 2,
});
```

Do not draw center-to-center arrows. Stop the arrowhead outside the target outline, keep at least 36 px from labels, and inspect the start, midpoint, and completed state.

## Scene Timing

Use `<Sequence>` for scene boundaries. Let each scene own its local reveal frame offsets, or subtract the scene start explicitly. Never mix absolute composition frames with unlabelled local frames.

## Narration

Place the final voice master under `public/audio/` and let the parent composition own audio:

```tsx
import {Audio} from '@remotion/media';
import {staticFile} from 'remotion';

<Audio src={staticFile('audio/voiceover.wav')} />
```

Do not make an illustration component responsible for audio playback.

## Aspect Ratios

Calculate safe margins, diagram scale, title size, and subtitle position from composition width and height. Review `16:9`, `9:16`, and `1:1` independently; do not crop a horizontal composition into a vertical deliverable.

## Exact Stroke Tracing

Use SVG path tracing and animate `strokeDashoffset` only when the user explicitly needs an authored pen path. Generated bitmap illustrations should continue to use region masks: they are faster, deterministic, and less likely to make the hand draw empty space.
