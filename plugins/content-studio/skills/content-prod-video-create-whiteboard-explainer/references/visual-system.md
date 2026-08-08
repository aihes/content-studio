# Whiteboard Visual System

## Canvas

| Aspect | Size | Title zone | Diagram zone | Subtitle zone |
|---|---:|---:|---:|---:|
| 16:9 | 1920×1080 | y 50–190 | y 210–820 | y 900–1030 |
| 9:16 | 1080×1920 | y 70–300 | y 330–1450 | y 1640–1840 |
| 1:1 | 1080×1080 | y 50–180 | y 200–780 | y 870–1030 |

Use `#FFFFFF` paper, `#172033` ink, `#1D72FF` primary emphasis, `#F7C948` attention, and `#36C275` success. Use red only for risk or failure.

## Region reveal

Define every reveal in scene coordinates:

```ts
type RevealRegion = {
  id: string;
  x: number;
  y: number;
  width: number;
  height: number;
  start: number;
  duration: number;
  direction: 'leftRight' | 'topDown';
};
```

Duplicate the full line-art image inside each clipped region. Increase the clip width for `leftRight` and height for `topDown`. Compute the marker tip from the same progress value. Measure the marker-tip pixel inside the PNG and subtract it after scale when positioning the hand image.

## Layout and arrows

- Prefer major elements as flat siblings on the scene canvas.
- If a child uses local coordinates, name them `localX` and `localY`.
- Anchor arrows to measured element boundaries, not centers.
- Keep 36 px between arrows and text, 48 px between visual groups, and at least 80 px from the frame edge at 1920×1080.
- Split a crowded relationship diagram across scenes instead of shrinking labels.

## Keyframe review

Review at minimum:

1. Empty or near-empty opening state.
2. Hook drawing midpoint.
3. Hook completed state.
4. Problem scene completed state.
5. Mental-model reveal midpoint.
6. Comparison or mechanism scene completed state.
7. Decision scene.
8. Closing frame with CTA or summary.

At every reveal midpoint, confirm that the marker tip is near the visible boundary and does not cover the subject being explained.
