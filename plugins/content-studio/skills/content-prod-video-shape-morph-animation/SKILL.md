---
name: content-prod-video-shape-morph-animation
description: Morph one set of closed shapes into another so it reads as a transformation rather than a cross-fade — a Chinese character opening into a flower, a logo becoming an icon, strokes becoming petals. Handles point correspondence, the normalized-frame interpolation that stops outlines pinching, and the travel-leads-shape timing that makes it feel alive. Use for 字变成花、汉字变形、形状变形、形变动画、图形过渡、logo 变形、笔画变花瓣、morph 动画, or whenever a shape transition looks like mush, folds through itself, or reads as a lazy dissolve.
---

# Shape Morph Animation

Turn N closed outlines into N other closed outlines, cleanly.

**The one thing to understand before touching code:** a morph is not a transition, it is a *correspondence* problem. Once both shapes are described as the same data structure — an ordered ring of N points — interpolating is trivial arithmetic. Every failure you will hit is a correspondence failure wearing a costume.

Read `references/principles.md` once before your first build. It is short and it is the whole skill.

## Workflow

### 1. Establish the pairing before anything else

Count the source shapes and the target shapes. The morph is only clean when it is **1:1**.

| Situation | What to do |
|---|---|
| Counts match | Ideal. Pair them and move on. |
| More targets than sources | Morph 1:1 into the first N targets; the extras **bloom out of the centre after the morph lands**, not during it. (This is how 花's 7 strokes became a lotus with 20 petals.) |
| More sources than targets | Send the extras to shared targets *or* have them shrink into the centre before the morph. Never split one source across two targets — the split is always visible. |

Pair by **centroid angle about a shared centre**, not by index. Sort both sets by angle and zip them. A shape in the upper-left then flies to the upper-left target: every piece takes the shortest legible path, and the viewer reads "it opened" instead of "parts teleported". `buildMorphPlan` does this by default (`pairBy: 'angle'`).

### 2. Get the source outlines

**Chinese character** — one command gets you per-stroke closed outlines (1024 grid, y-up):

```bash
scripts/fetch-glyph.sh 花 src/glyph.json
```

Pick characters with **6–9 strokes**; that is the range where one-stroke-per-target stays legible. Check the stroke count before promising the user a design.

**Anything else** — supply SVG `d` strings. They must be *closed* outlines (fillable silhouettes), not open strokes.

> **Author targets in their final positions.** `buildMorphPlan` reads each
> target's placement out of the path itself, so bake rotation and translation
> into the coordinates. Handing it nine identical shapes stacked at the origin
> and fixing placement afterwards makes the angle pairing degenerate — every
> target has the same bearing, so the pairing is arbitrary and pieces cross the
> frame to reach a slot next to where they started.

### 3. Build the plan and render

Copy `scripts/morph.ts` into the production's `src/`. It has no dependencies.

```ts
const plan = buildMorphPlan(sourcePaths, targetPaths, {samples: 240});

// per frame, per pair:
const {tShape, tMove} = morphTiming(frame, i, {
  start: 136, span: 104, stagger: 6, lead: 14,
});
const ring = morphAt(plan.pairs[i], tShape, tMove);
<path d={ringToPath(ring)} fill={...} />
```

`lead: 14` is the travel-leads-shape offset. Keep it. See §5.

### 4. Probe the midpoint — this step is not optional

Render a still at **the middle of the morph**, not the ends. Endpoints always look right; `t ≈ 0.5` is where a broken correspondence is visible and it is the only frame that tells you anything.

```bash
scripts/probe-midpoint.sh <CompositionId> <morphStartFrame> <morphEndFrame>
```

Pass the **end frame of the whole group**, not one piece's span — with stagger
and lead the group finishes at roughly `start + (count-1)*stagger + span + lead`.

Then actually look at the image. You are checking for exactly one thing: **does any outline have a concave dent or a crossing edge?** If yes, go to `references/troubleshooting.md` — do not start tuning easing curves.

### 5. Make it feel alive, not just correct

Correctness gets you a clean shape. These get you something worth watching:

- **Travel leads, shape follows.** Offset the shape interpolation ~14 frames behind the positional one. The piece is already flying outward before it stops looking like its old self. Synchronised = dissolve; offset = bloom. This is the single highest-leverage line in the whole technique.
- **Stagger by ~6 frames** across pieces so a wave runs through the group. Larger staggers (>10) break the group into separate events and read as sequential, not simultaneous.
- **Arc the flight.** Add a `sin(t·π)` outward bulge to the travel path so nothing moves in a dead straight line.
- **Smooth the output.** `ringToPath` emits Catmull-Rom → cubic béziers by default. Never ship the raw sampled polygon: faceted edges make organic shapes look cheap.
- **Carry colour through the morph**, interpolating gradient stops on `tShape`. The piece should stop being ink at the same rate it stops being a stroke.

### 6. Land it

Give the settled shapes a slow breath (`sin(frame/38)` at ~1.5% scale) and, if there is a stem or anchor, a low-frequency sway pivoting **at the anchor point**. A morph that freezes dead on the last frame undoes the life you just built.

## Hard-won constraints

- **Sampling needs no parser.** Remotion runs in Chromium, so `getTotalLength()` / `getPointAtLength()` samples any path — arcs, béziers, everything. Do not add a path-parsing dependency.
- **Both rings must wind the same way.** Opposite winding flips the shape inside-out mid-morph. `buildMorphPlan` fixes this via signed area.
- **Demo on the hardest pair.** When previewing the technique, use the most awkward source (long, thin, bent) against the fattest target. A demo on an easy pair proves nothing and hides the bug until late.
- **Determinism.** Solve sampling and correspondence once in `useMemo`, drive everything else from `useCurrentFrame()`. No `Math.random`, no ticker.

## Files

| Path | What it is |
|---|---|
| `scripts/morph.ts` | The engine. Dependency-free, copy into `src/`. |
| `scripts/fetch-glyph.sh` | Per-stroke outlines for any Chinese character. |
| `scripts/probe-midpoint.sh` | Renders the frames that actually reveal bugs. |
| `references/principles.md` | Why normalisation works. Read once. |
| `references/troubleshooting.md` | Symptom → cause → fix. Read when it looks wrong. |
| `assets/example-rosette.tsx` | Smallest complete build: 春 (9 strokes) → 9-leaf rosette using only the public API. Copy this shape when starting. |

## Worked examples in this repo

- `productions/2026-07-25--hua-character-bloom` — 花 → lotus, 7 strokes → 7 petals + inner bloom, held in a hand.
- `productions/2026-07-26--hua-morph-tutorial` — the principle explained on screen, including the failure case rendered on purpose.
