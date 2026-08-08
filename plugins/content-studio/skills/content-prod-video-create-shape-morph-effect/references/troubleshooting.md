# Troubleshooting

Every entry here was hit for real while building `productions/2026-07-25--hua-character-bloom`.
Read the symptom column first, and **resist the urge to tune easing** — none of
these are timing bugs.

## Symptom → cause → fix

| What you see | Actual cause | Fix |
|---|---|---|
| A **concave dent** appears mid-morph that exists in neither end shape | The two outlines are being compared where they *sit*. A long thin shape and a fat one distribute their perimeter completely differently, so point *i* on one is semantically nowhere near point *i* on the other. | Normalise before comparing: `buildMorphPlan` does this. If you hand-rolled it, interpolate in canonical frames and lerp placement separately. This is the big one. |
| The shape briefly turns **inside-out** | Opposite winding directions. | `matchWinding` (already inside `correspond`). Check signed area. |
| The outline **swirls / twists** into place | Point counts and winding are fine, but the start indices don't correspond — point 0 of A is at the tip while point 0 of B is on the flank. | `alignStart` (inside `correspond`). Never skip it because "the shapes look similar". |
| Outline looks **faceted / polygonal** | You emitted the sampled polygon directly. | `ringToPath(ring)` — smoothing is on by default. Only pass `false` when you *want* hard edges. |
| Geometrically clean but reads as a **lazy dissolve** | `tShape` and `tMove` are the same value. | Offset them: `morphTiming(..., {lead: 14})`. Travel leads, shape follows. |
| Pieces arrive as **separate events** rather than one gesture | Stagger too large. | Drop to ~6 frames. Above ~10 the group stops reading as a group. |
| One piece **visibly splits** or gets squashed | You mapped one source onto two targets (or vice versa). | Restore 1:1. Surplus targets bloom from the centre *after*; surplus sources retire *before*. |
| Pieces **teleport** across the frame | Paired by index instead of by position. | `pairBy: 'angle'` (default). |
| Movement feels **mechanical** | Everything travels in straight lines. | Add the outward arc: `morphAt(pair, tS, tM, 44, center)`. |
| Renders **blank** or throws in headless Chromium | `getPointAtLength` needs a real DOM. | It exists in Remotion's Chromium. If you moved sampling to Node, move it back into the component (inside `useMemo`). |
| Morph **differs between renders / won't seek** | Non-deterministic input — `Math.random`, `Date.now`, a running ticker. | Solve sampling + correspondence once in `useMemo`; drive everything else from `useCurrentFrame()`. |
| `interpolate` throws *"inputRange must be strictly monotonically increasing"* | A zero-length fade window, e.g. `win(f, a, b, 20, 0)`. | Guard zero-length ranges in your helper rather than at every call site. |

## The check that catches most of this

Render `t ≈ 0.35 / 0.5 / 0.65` and look at them:

```bash
scripts/probe-midpoint.sh <CompositionId> <morphStart> <morphSpan>
```

The endpoints of a morph are just the two source shapes — they look correct no
matter how broken the middle is. If you only ever render frame 0 and the last
frame, you will ship a folded outline.

## File-size triage is a weak signal here

A blank 1080p PNG is ~10–40 KB and real content is usually 150 KB+, which is a
fine first-pass filter for *black* frames. But a morph on flat paper is mostly
background, so a perfectly good frame can land near 80 KB — and a badly pinched
shape is often *larger* than a clean one. Use size to catch empty renders only.
Judge morph quality by looking.
