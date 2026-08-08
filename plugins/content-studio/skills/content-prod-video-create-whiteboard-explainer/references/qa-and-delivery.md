# QA and Delivery

## Preproduction Gate

- Brief, voiceover draft, scene plan, and source notes exist.
- Every scene has one claim and a drawable subject-action-consequence proposition.
- Hook, mental-model, and decision keyframes have been reviewed.
- TTS or final narration has not been generated before visual approval.

## Frame Review

Inspect at least eight frames at full output size:

1. Opening state.
2. Hook reveal midpoint.
3. Hook completed state.
4. Problem completed state.
5. Mental-model midpoint.
6. Mechanism or comparison completed state.
7. Decision state.
8. Closing frame.

At reveal midpoints, verify the marker tip follows the visible boundary. Check title, diagram, subtitles, arrows, source notes, and progress indicators for collisions.

## Commands

```bash
npm run typecheck
npm run still
npm run render
ffprobe -v error \
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,pix_fmt \
  -show_entries format=duration \
  -of json out/video.mp4
ffmpeg -v error -i out/video.mp4 -f null -
```

## Acceptance Criteria

- Main claim is readable in under one second.
- No meaningful element crosses the safe area.
- Hand and drawing use one coordinate system.
- Arrows stop outside target interiors and avoid text.
- Subtitles reflect final audio timing and use no more than two readable lines.
- H.264 output uses `yuv420p`; audio is AAC when narration is present.
- Narration is mastered to the production target without clipping; keep true peak at or below about `-2 dBTP`.
- Opening, middle, and ending subtitle cues have been checked against the first spoken word.
- Full decode produces no error.
- Package and output contain no API keys, private source documents, or unlicensed redistributable assets.
