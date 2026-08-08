---
name: content-prod-video-add-robot-presenter-overlay
description: Add a stable lower-right circular robot presenter overlay to an existing or new tutorial video using a fixed generic robot base, Rhubarb phonetic mouth cues, and frame-driven Remotion playback. Use for 右下角圆形头像、机器人讲解员、Rhubarb 对嘴、教程头像叠加、圆形自拍气泡, or fixing avatar jitter caused by whole-character frame swapping.
---

# Add Robot Presenter Overlay

Build the presenter as one fixed character image plus an independent SVG mouth layer. Keep narration, lip-sync generation, and video composition as deterministic stages.

## Workflow

1. Confirm the target production, aspect ratio, narration text, and whether existing audio should be reused. Default to `16:9` and a 304 px lower-right bubble.
2. Generate narration with `$content-prod-voice-doubao-tts-generation` or another authorized voice source. The public default is a generic official voice.
3. Generate local Rhubarb cues:

   ```bash
   python3 scripts/generate_mouth_cues.py \
     --audio /absolute/path/to/voiceover.wav \
     --output /absolute/path/to/mouth-cues.json
   ```

4. Initialize an existing Remotion production without overwriting files:

   ```bash
   python3 scripts/init_robot_presenter.py /absolute/path/to/production
   ```

5. Read [references/pipeline.md](references/pipeline.md), load the cues, render `<RobotCirclePresenter cues={cues.mouthCues} />`, and keep `<Audio>` in the parent composition.
6. Build a local review page before the final render:

   ```bash
   python3 scripts/build_preview.py \
     --audio /absolute/path/to/voiceover.wav \
     --cues /absolute/path/to/mouth-cues.json \
     --output /absolute/path/to/reports/robot-presenter-preview
   ```

## Hard Rules

- Drive mouth changes from `useCurrentFrame()` and composition FPS. Never use CSS animation, timers, `requestAnimationFrame`, or wall-clock time.
- Keep one fixed robot base image. Change only the SVG mouth path.
- Keep audio in the parent Remotion composition; this component owns only visuals.
- Default to `size=304`, `right=42`, and `bottom=42`. Measure the anchor when replacing the public robot.
- Do not copy credentials, generated audio, private character presets, test footage, or cloned-voice identifiers into this Skill.

## Delivery Check

- Rhubarb cues contain only `A-H` or `X`, are ordered and non-overlapping, and cover the spoken duration.
- Re-running the initializer skips existing files and leaves them byte-identical.
- The HTML review page plays locally and shows the active cue.
- Every visible pixel outside the mouth region remains stable across cue changes.
- `ffprobe` confirms the requested dimensions plus H.264 video and AAC audio for MP4 delivery.

Read [references/presenter-spec.md](references/presenter-spec.md) before changing the avatar, circle treatment, mouth paths, or anchors.
