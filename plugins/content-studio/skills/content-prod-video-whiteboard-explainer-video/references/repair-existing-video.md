# Repair an Existing Hand-Drawn Video

Patch the source composition, assets, cues, or timing data. Never repair a rendered MP4 when the production source exists.

## Diagnose in Layer Order

1. **Story:** each scene must express one claim and remain understandable with narration muted.
2. **Layout:** titles, diagrams, subtitles, progress indicators, and sources must occupy separate safe zones.
3. **Coordinates:** keep major elements as flat scene siblings; use explicitly named local coordinates inside transformed containers.
4. **Reveal:** the visible line-art boundary and marker tip must come from the same progress value.
5. **Hand:** anchor the measured source tip, not the PNG center; mirror or relayout before shrinking it.
6. **Arrows:** derive endpoints from source and target bounds; never guess center coordinates.
7. **Subtitles:** align revised cues to the first spoken word in the final audio.
8. **Export:** verify dimensions, frame rate, codecs, pixel format, duration, and a full decode.

## Frequent Failure Patterns

- **Pen drift:** the hand uses an independent interpolation or a different frame origin. Reuse the reveal progress and scene-local frame.
- **Arrow offset:** a child receives global coordinates inside an already translated panel. Flatten the layer or convert to named local coordinates.
- **Clipping:** a scaled or translated element crosses the composition safe area. Inspect the exact problematic frame at output size.
- **Crowding:** multiple relationships compete in one diagram. Split the diagram into sequential regions or scenes.
- **Late subtitles:** timings came from an earlier voice draft or old cue grouping. Realign against the final master.
- **Fake hand:** a cursor, thin pen icon, or small SVG replaces the bundled real hand. Restore the canonical PNG and measured tip.
- **Wrong aspect conversion:** a vertical composition was cropped or scaled into 16:9. Redesign the layout for the target canvas.

## Review Evidence

Export the failing frame plus corrected start, midpoint, and completed states. For every important arrow and reveal, inspect all three states before rendering the full video. Preserve already-approved narration, sources, and visual direction unless the requested repair requires changing them.
