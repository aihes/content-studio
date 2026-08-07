# Whiteboard Asset Production

## Asset Contract

Prefer assets with:

- Transparent background or pure `#FFFFFF` paper.
- Charcoal outlines near `#172033`.
- One isolated subject or one coherent diagram per file.
- No embedded labels, subtitles, logos, watermarks, shadows, gradients, or photorealistic background.
- Enough empty space around the subject for arrows and the moving hand.

Store final assets under `public/whiteboard-assets/`. Record the source URL, creator, license, and intended scene in `source_note.md`.

## Generate Line Art

Use a prompt structure like:

```text
Clean educational whiteboard line-art illustration of [subject and action].
Black charcoal outlines on a pure white background, restrained blue accent only,
simple readable silhouette, generous negative space, no text, no logo,
no watermark, no frame, no gradient, no photorealism.
```

Generate separate files for separate reveal groups. Do not ask an image model to render readable Chinese labels; add labels in Remotion.

## Choose Reveal Technique

- Use a rectangular region reveal for generated PNG, JPEG, or complex SVG artwork.
- Split the artwork into multiple regions when the visual reading order changes.
- Use SVG path tracing only when the exact path order is authored and meaningful.
- Do not use a single left-to-right wipe across unrelated objects; it makes the hand appear to draw empty space.

## Measure the Hand or Marker

The included `hand-marker.png` is a locally generated, transparent real-hand asset holding a broad whiteboard marker. Its measured marker tip is `(114, 1098)` in the `941×1672` source image.

Canonical asset contract:

- Path: `assets/hand-marker.png`
- Source size: `941×1672`
- Marker-tip coordinate: `(114, 1098)`
- SHA-256: `be7cdca6510676328f47c0ead488e5b8f8647fe1fed8d5112e102d667e51ff1f`
- Initial displayed width: about `18%` of a 16:9 canvas or `24–28%` of a 9:16 canvas

For a replacement:

1. Use a transparent PNG or SVG.
2. Measure the marker tip in source pixels.
3. Pass that point as `sourceTipX` and `sourceTipY`.
4. Render a reveal midpoint and verify the tip touches the visible boundary.
5. Keep the hand from covering the subject or subtitles.

If a replacement is generated against a solid background, use the current Codex built-in image editing capability to remove that background, or use a user-selected local image tool. Write the transparent result to the production output directory; do not depend on a copied plugin-level `imagegen` Skill or a fixed Codex installation path.

Remeasure the tip after cropping or removing the background. Do not inherit `(114, 1098)` from the bundled asset when the pixel dimensions changed.

## Licensing Boundary

Do not package downloaded stock assets unless their license permits redistribution. The bundled hand-marker is project-created; shared packages must otherwise contain only project-created assets or instructions for acquiring recipient-owned assets.
