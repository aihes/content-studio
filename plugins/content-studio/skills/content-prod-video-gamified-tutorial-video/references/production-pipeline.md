# Production Pipeline

## Responsibilities

- Godot owns deterministic gameplay animation, collision-like timing, camera paths, 2D/2.5D maps, and sprite effects.
- Blender owns 3D characters, staging, lighting, camera animation, and cinematic render passes.
- Remotion owns editorial timing, narration alignment, captions, overlays, transitions, and final visual assembly.
- TTS owns narration only. Generate after approval and lock timing before final scene polish.
- FFmpeg owns loudness, music ducking, codec output, and contact-sheet extraction.

## Recommended Order

1. Freeze `approval.json`.
2. Lock narration text and generate TTS.
3. Build `scenes.json` against measured narration timestamps.
4. Create an animatic with low-cost proxies.
5. Render gameplay and 3D passes on the Mac mini.
6. Composite in Remotion.
7. Mix narration, music, and effects; preserve narration clarity.
8. Render `final.mp4`, create cover and contact sheet, then validate.

## Motion Standard

No shot should be static without a teaching reason. Use idle animation, environmental movement, parallax, camera drift, particles, anticipation, and reaction. Pause only at a key learning beat, typically 0.5 to 1 second, then resume purposeful motion.

## Sync Standard

Time each action to narration meaning, not sentence boundaries alone. Boss attacks should embody the misconception while the narration names it. A skill should visibly solve the problem at the moment its principle is explained.
