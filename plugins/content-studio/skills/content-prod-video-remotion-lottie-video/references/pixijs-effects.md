# PixiJS Effects For Remotion Videos

Use PixiJS when a Remotion video needs richer procedural 2D visuals than CSS, SVG, or Lottie can comfortably express.

Good fits:

- Particle fields, starfields, sparks, embers, snow, data rain.
- Energy lines, glowing networks, AI node activations, tool-call trails.
- Liquid/noise backgrounds, soft light sweeps, shockwaves, heat-map overlays.
- Sprite bursts, game-like UI, drag trails, cursor ghosts.

Poor fits:

- Accurate subtitles, source labels, code blocks, CTA text, or dense Chinese typography. Keep these in React/Remotion.
- Heavy 3D scenes. Use Three.js or Blender instead.
- Effects that make Remotion preview unstable. Pre-render them as clips.

## Installation

Only add PixiJS when the project needs it:

```bash
npm i pixi.js
```

PixiJS v8 uses async `Application.init()`:

```ts
import {Application} from 'pixi.js';

const app = new Application();

await app.init({
  width: 1080,
  height: 1920,
  backgroundAlpha: 0,
  antialias: true,
  preference: 'webgl',
  autoStart: false,
});

document.body.appendChild(app.canvas);
```

## Remotion Integration

Remotion renders by frame number. Final PixiJS effects should be deterministic from `frame`, not advanced by real time.

Use this pattern:

1. Initialize PixiJS once.
2. Use `delayRender` until the app and assets are ready.
3. On each Remotion frame, update object positions from `frame`.
4. Manually render the stage.

```tsx
import {useEffect, useRef, useState} from 'react';
import {continueRender, delayRender, useCurrentFrame, useVideoConfig} from 'remotion';
import {Application, Container, Graphics} from 'pixi.js';

export const PixiParticles = () => {
  const hostRef = useRef<HTMLDivElement>(null);
  const appRef = useRef<Application | null>(null);
  const layerRef = useRef<Container | null>(null);
  const [handle] = useState(() => delayRender('init pixi'));
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();

  useEffect(() => {
    let disposed = false;

    (async () => {
      const app = new Application();
      await app.init({
        width,
        height,
        backgroundAlpha: 0,
        antialias: true,
        preference: 'webgl',
        autoStart: false,
      });

      if (disposed || !hostRef.current) {
        app.destroy(true);
        return;
      }

      hostRef.current.appendChild(app.canvas);
      appRef.current = app;

      const layer = new Container();
      app.stage.addChild(layer);
      layerRef.current = layer;

      continueRender(handle);
    })();

    return () => {
      disposed = true;
      appRef.current?.destroy(true);
      appRef.current = null;
      layerRef.current = null;
    };
  }, [handle, height, width]);

  useEffect(() => {
    const app = appRef.current;
    const layer = layerRef.current;
    if (!app || !layer) return;

    const t = frame / fps;
    layer.removeChildren();

    for (let i = 0; i < 96; i++) {
      const x = ((i * 97 + frame * 2.2) % width);
      const y = (height * 0.2) + Math.sin(t * 1.6 + i * 0.41) * 180 + (i % 16) * 72;
      const alpha = 0.25 + 0.55 * Math.sin(t * 2 + i);

      const dot = new Graphics()
        .circle(0, 0, 4 + (i % 5))
        .fill({color: 0x7dd3fc, alpha});

      dot.x = x;
      dot.y = y % height;
      layer.addChild(dot);
    }

    app.renderer.render(app.stage);
  }, [fps, frame, height, width]);

  return <div ref={hostRef} style={{position: 'absolute', inset: 0, pointerEvents: 'none'}} />;
};
```

Notes:

- Use stable formulas, seeded arrays, or index-based pseudo-randomness. Avoid `Math.random()` inside render updates.
- Reusing `Graphics` objects is faster than clearing/recreating everything. The snippet above favors readability; optimize for production if it gets slow.
- If textures or sprites are loaded with `Assets.load()`, keep the `delayRender` handle open until loading finishes.
- Make the canvas transparent with `backgroundAlpha: 0` when it is an overlay.

## Pre-Render Path

Use this when the effect is heavy, hard to synchronize, or unreliable inside Remotion.

1. Build a standalone PixiJS page or script for the effect.
2. Render it at target dimensions and FPS.
3. Export `public/clips/pixi-effect.webm` for alpha or `public/clips/pixi-effect.mp4` for opaque backgrounds.
4. Use Remotion `<Video>` to composite the clip with subtitles, cards, TTS, and BGM.

```tsx
<Video
  src={staticFile('clips/pixi-effect.webm')}
  muted
  loop
  style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}}
/>
```

## Decision Rule

- CSS/SVG: simple text, cards, arrows, charts, deterministic diagrams.
- Lottie: reusable vector motion, icons, loaders, shape transitions.
- PixiJS: procedural 2D effects, particles, glow, sprites, fluid-ish backgrounds.
- Three.js: real 3D objects, camera, lighting, materials.
- Blender: high-end offline 3D assets or physically richer renders.
