# Seed3D Input Preparation

## Strong Inputs

- One character or object with a complete, readable silhouette.
- Front or three-quarter view; neutral standing pose for characters.
- Arms separated slightly from the torso and legs separated enough to reveal topology.
- Even lighting, sharp subject edges, and a plain or easily removable background.
- Visible material cues for metal, fabric, plastic, skin, glass, and emissive parts.
- Resolution high enough to preserve facial and costume details without compression artifacts.

## Avoid

- Cropped feet, hidden hands, crossed limbs, heavy motion blur, or overlapping props.
- Multiple characters unless a fused single model is genuinely desired.
- Dramatic perspective, fisheye distortion, deep shadows, or a background similar to the subject color.
- Transparent effects, loose hair strands, smoke, particles, or text expected to become clean geometry.
- Reference sheets containing several views in one image; use the clearest single view for v1.

## Character Planning

If later animation is likely, start with a neutral pose and simple limb separation. Seed3D does not guarantee animation topology. Generate the visual asset first, inspect topology and part separation, then choose rigging, retopology, or rigid-part animation.

## Parameter Choice

- `low`: quick shape test or distant background asset.
- `medium`: default balance for Blender scenes and tutorial videos.
- `high`: close-up hero asset only when the input contains enough real detail and the downstream scene can afford the geometry.

Use the intended real-world target height during Blender preparation so cameras, lights, physics, and imported scenes remain predictable.
