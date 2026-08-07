# Spatial Screen Techniques

Use this reference for Remotion scenes that need 首屏空间感, screen tilt, floating browser/product panels, screenshot fly-ins, focus zooms, cursor guidance, or CSS 3D 倾斜.

## CSS 3D Screen Tilt

Use a parent perspective stage and child panels with deterministic frame-driven transforms.

```tsx
<AbsoluteFill style={{background: '#05070B', perspective: 1080}}>
  <div
    style={{
      transformStyle: 'preserve-3d',
      transform: `scale(${scale}) rotateX(${rotateX}deg) rotateY(${rotateY}deg) rotateZ(${rotateZ}deg)`,
    }}
  >
    <BrowserPanel />
  </div>
</AbsoluteFill>
```

Good starting ranges:

- Subtle product tilt: `perspective 1000-1200`, `rotateX 4-9`, `rotateY -4..-8`, `rotateZ -1..-2`.
- Strong social-video tilt: `perspective 700-900`, `rotateX 10-14`, `rotateY -10..-16`, `rotateZ -3..-5`.
- Avoid extreme tilt when the screenshot text must be read.

Drive values from `useCurrentFrame()`, `interpolate()`, `spring()`, or a local easing helper. Avoid CSS transitions because Remotion rendering should be frame-indexed.

## Layered Screen Depth

Depth comes from more than rotation:

- Add `translateZ(20px-90px)` to foreground panels.
- Use a crisp border, restrained shadow, and optional inner highlight.
- Dim old/baseline screens with `opacity`, `filter: saturate(0.7) brightness(0.75)`, or lower `translateZ`.
- Keep the target screen brighter and closer to camera.

```tsx
const depth = interpolate(frame, [30, 80], [0, 72], {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
});

const panelStyle: React.CSSProperties = {
  transform: `translateZ(${depth}px) rotateY(-8deg)`,
  border: '1px solid rgba(255,255,255,0.18)',
  boxShadow: '0 28px 90px rgba(0,0,0,0.45)',
};
```

## Perspective Grid Stage

For the black-grid spatial opening, SVG is deterministic and renders cleanly in Remotion.

Implementation pattern:

- Draw a top grid and bottom grid as separate SVG layers.
- Use a horizon line around the vertical center.
- Vertical lines converge toward the horizon.
- Horizontal lines get closer together near the horizon.
- Fade the grid near the center so it does not compete with the UI panels.

```tsx
const verticalLines = new Array(19).fill(0).map((_, i) => {
  const t = i / 18;
  const x = interpolate(t, [0, 1], [-360, 1440]);
  return <line key={i} x1={x} y1={0} x2={540} y2={540} />;
});
```

Use low-opacity strokes such as `rgba(255,255,255,0.22)`. The grid should create space, not become the subject.

## Focus Zoom / Evidence Zoom

Use a crop container when the narration needs to point to a specific region of a screenshot or product UI.

```tsx
<div style={{width: 920, height: 520, overflow: 'hidden', borderRadius: 18}}>
  <Img
    src={staticFile('images/product-screen.png')}
    style={{
      width: 920,
      transformOrigin: '42% 36%',
      transform: `translate(${x}px, ${y}px) scale(${zoom})`,
    }}
  />
</div>
```

Timing pattern:

- `0-12f`: establish the full screen.
- `12-34f`: move cursor or callout to the target.
- `34-70f`: scale and translate into the exact region.
- `70-120f`: hold long enough for the viewer to read the evidence.
- `120f+`: exit or reveal conclusion.

Never zoom without explaining what the viewer should notice.

## Cursor And Callout Timing

Use a cursor, outline, or label to guide attention:

- Red or orange: problem, risk, weak baseline, AI default mistake.
- Green or cyan: solution, validated state, recommended path.
- Keep at most two active callouts per scene.
- Make the callout appear just before or exactly on the spoken keyword.
- Use local Remotion text; do not bake callout text into generated images.

```tsx
const cursorIn = spring({frame: frame - 40, fps, config: {damping: 16}});
const cursorX = interpolate(cursorIn, [0, 1], [680, 420]);
const cursorY = interpolate(cursorIn, [0, 1], [620, 380]);
```

## Opening Shot Template

For a 6-8 second social-video first screen:

- `0-20f`: grid fades in and panels enter.
- `20-60f`: title/thesis appears; panels settle.
- `60-120f`: panels tilt or split into comparison.
- `120-180f`: focus zoom or cursor reveals the first proof.
- `180-240f`: conclusion or transition caption lands.

This template is a starting rhythm. Adjust it to final voiceover duration.

## Common Failure Modes

- Over-tilt makes screenshot text unreadable.
- The screenshot is cropped before the viewer understands the full context.
- Red boxes point to the wrong location after scaling or responsive layout changes.
- Empty cards look like placeholders; fill them with evidence or remove them.
- The grid is too bright and competes with the product UI.
- Captions overlap the product screen, player controls, or platform safe area.
- Motion is decorative and does not explain, compare, locate, zoom evidence, or conclude.
