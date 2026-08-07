# Whiteboard Audio and Subtitles

## Narration

Generate or record narration only after representative keyframes are approved. Use `$content-prod-voice-doubao-tts-generation` with an official voice or another voice the user is authorized to use; keep credentials and custom voice identifiers outside shared packages.

Treat the final mastered narration as the timing source. Store it under `public/audio/` when Remotion owns final assembly, and let the parent composition render `<Audio>` rather than coupling playback to an illustration component.

## Subtitle Timing

- Obtain word or phrase timestamps from the final audio using ASR or forced alignment.
- Correct recognized text against `voiceover.txt`.
- Keep one or two short lines per cue.
- If a cue is shortened, paraphrased, or regrouped, recompute its start from the first spoken word in the revised cue.
- Make the cue fully visible at the spoken phrase or about `0.10–0.20s` before it; avoid slow fade-ins.
- Inspect subtitle-bearing frames from the opening, middle, and ending.

Render subtitles inside Remotion when local ffmpeg lacks reliable `ass`, `subtitles`, or `drawtext` filters. Reserve the bottom-safe zone and move progress indicators, source notes, and callouts away from it.

## Final Mix

Use H.264/yuv420p video and AAC stereo audio. Normalize narration to the production target; `-16 LUFS` integrated and at most `-2 dBTP` are safe defaults for a spoken explainer. Do not add background music unless it helps pacing and its license is recorded.

Verify:

```bash
ffprobe -v error \
  -show_entries stream=index,codec_type,codec_name,sample_rate,channels,width,height,r_frame_rate,pix_fmt \
  -show_entries format=duration \
  -of json out/video.mp4
ffmpeg -v error -i out/video.mp4 -f null -
```
