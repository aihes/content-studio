# Workflows

## Xiaohongshu Card Package

Use `xhs-note-creator` to turn Markdown into image cards.

This plugin only supports rendering. It does not publish to Xiaohongshu or manage cookies.

## Mandarin Social Video

Use:

1. `doubao-tts-generation` for Mandarin narration.
2. `doubao-music-generation` for instrumental BGM.
3. local `ffmpeg` composition for final packaging.

Export H.264 MP4 with AAC audio and `+faststart` for social upload.

## Premium Seedance Clip

Use `seedance-video-generation` only when premium generated B-roll is justified.

Recommended flow:

1. Generate video with `generate_audio=false`.
2. Generate narration and BGM separately.
3. Mix, subtitle, and package locally.
4. Verify with `ffprobe` and `volumedetect`.

## English Learning Video

Use:

1. `english-word-theater-video` for fictional word-theater scenes.
2. `real-world-english-clip-maker` for source-backed phrase explainers.
3. an external English TTS provider if voiceover is required.

If no English TTS provider is installed, produce script, subtitles, clip plan, and XHS copy first.

## Image And Illustration

Use:

- `imagegen` for built-in image generation and editing.
- `poe-image-gen` or `gemini-image-gen` when configured.
- `image-styles` for prompt style references.
- `ian-xiaohei-illustrations` for Xiaohei-style article illustrations.
