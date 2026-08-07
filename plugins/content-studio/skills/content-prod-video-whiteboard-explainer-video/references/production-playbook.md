# Whiteboard Production Playbook

## Deliverables

Produce these artifacts in order:

1. `video_brief.md`: audience, communication goal, hook, core claim, closing action.
2. `voiceover.txt`: spoken-first narration with natural paragraph breaks.
3. `scenes.json`: one claim and one drawable proposition per scene.
4. `source_note.md`: claims, sources, dates, and asset licenses.
5. `preproduction/keyframes/`: at least three representative review frames.
6. `audio/`: final narration master and optional licensed music.
7. `subtitles/`: timestamped cues derived from the final narration master.
8. `out/visual-only.mp4`: optional review render without final audio.
9. `out/cover.png`: platform-ready cover when requested.
10. `out/video.mp4`: verified H.264/AAC delivery.
11. `qa/`: reviewed keyframes and verification notes.

## End-to-End Sequence

### 1. Define the lesson

Write one sentence for each:

- What should the audience understand or do afterward?
- What mistaken belief or costly behavior does the opening expose?
- What single mental model should remain after the video ends?

Reject topics that still require multiple unrelated conclusions. Split them into separate videos.

### 2. Write spoken-first narration

Use `hook → problem → model → mechanism or choices → decision → close`. Keep on-screen words to labels and decisions; do not duplicate narration as paragraphs.

Attach a visual proposition to each paragraph:

```json
{
  "claim": "Repeated questions consume team time",
  "spoken_text": "同一个问题，每周都有人重新问一遍。",
  "visual_proposition": {
    "subject": "three teammates and one repeated chat bubble",
    "action": "the same bubble loops between them",
    "consequence": "a clock loses visible segments"
  }
}
```

### 3. Plan scenes before assets

Give every scene one focal point and a visible state change. Introduce a meaningful change every 4–8 seconds and pause 0.4–1.0 seconds after a major reveal.

Do not collect assets before the scene list is stable. Search or generate only what a named scene requires.

### 4. Build the preproduction gate

Render at least:

- Hook midpoint.
- Mental-model completed state.
- Decision or closing frame.

Review comprehension, hierarchy, safe areas, marker alignment, and whether the frame still communicates when muted. Revise before TTS.

### 5. Add narration and subtitles

Generate or record narration only after keyframe approval. Use a voice owned or authorized by the producer. Derive timing from the final mastered file, not an earlier draft.

Keep subtitles in their reserved zone. Use one or two short lines, high contrast, and timing aligned to the first spoken word.

Do not estimate timing from character counts. If cues are shortened or regrouped after alignment, recompute their starts from the first spoken word in each revised cue. Follow `audio-and-subtitles.md`.

### 6. Render and verify

Render representative frames, then the full video. Complete the checks in `qa-and-delivery.md`. Keep source notes and license records beside the production.
