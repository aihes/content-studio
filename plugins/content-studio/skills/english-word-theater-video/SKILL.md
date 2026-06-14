---
name: english-word-theater-video
description: Create short English vocabulary learning videos with a tiny two-person scene, Seedance or existing B-roll, pluggable English TTS dialogue with male/male, male/female, or female/female casting, light subtitles, a final word card, and repeated slow pronunciation. Use when the user asks to learn a word, make an English word theater video, 单词小剧场, 英语单词记忆视频, or a Xiaohongshu/TikTok vocabulary short.
---

# English Word Theater Video

Use this skill to create a social short that teaches one English word through a tiny memorable scene, then reinforces the word with pronunciation and meaning.

## Default Output

- Platform: Xiaohongshu / TikTok style vertical short.
- Format: `720x1280`, `24fps`, H.264 MP4 + AAC audio, `+faststart`.
- Duration: default `10s`.
- Structure:
  1. A short two-person scene sets up the emotion or situation.
  2. The target word appears naturally as the punchline.
  3. A final word card appears.
  4. The target word is read slowly once or twice while the card stays on screen.

## Production Rules

- Use `seedance-video-generation` only when premium motion is worth the cost.
- Prefer picture-only Seedance: do not ask Seedance to render readable text or audio.
- Never regenerate paid Seedance output just to fix subtitles, timing, audio, or ending length; repair locally with ffmpeg.
- Use an external English TTS provider for dialogue. This plugin does not bundle an English TTS account or key. Avoid macOS `say` for final versions unless the user only wants a rough draft.
- For Chinese/Mandarin videos, do not default to ElevenLabs; use Chinese-native TTS instead.
- Add light ambient noise under dialogue so non-speaking gaps are not dead silent.
- Do not rely on Seedance for accurate mouth/lip synchronization with external English TTS. Use Seedance as visual B-roll or scene acting. For a talking-head or singing/reading video where mouth shape must match audio, use `heygen-lipsync-music-avatar` or another dedicated lip-sync workflow.

## Visual Casting Defaults

- Default to fictional Western / English-speaking young adult characters for English vocabulary shorts, unless the user explicitly asks for Asian, mixed, or another look.
- When writing Seedance prompts, state the casting early and concretely, for example: `two fictional Western young adult characters`, `natural English-speaking office scene`, or `modern Western city social short`.
- Repeat the casting in constraints when it matters: `keep both characters Western-presenting; natural English-speaking facial performance; no face drift`.
- During frame review, if Seedance clearly drifts away from the requested Western-presenting casting or looks unnatural for English dialogue, mention it before spending time on final post-production. Do not regenerate paid video automatically unless the user approves the extra cost.

## Script Pattern

For each target word, produce this compact brief before generation:

```text
Target word:
Meaning:
Memory hook:
Scene:
Characters:
Dialogue timing:
Final card:
Pronunciation reinforcement:
```

The scene should be specific and slightly surprising, but emotionally obvious. Good examples:

- `overwhelmed`: papers/tasks pile up until the character says "I'm overwhelmed."
- `awkward`: two people wave the wrong way and freeze.
- `cringe`: someone proudly shows something painfully embarrassing.
- `negotiate`: one person keeps trading small favors until the other says the word.

## Timing Template

Default 10-second timing:

```text
0.00-1.40  Scene line 1
1.40-5.00  Scene line 2
5.00-6.20  Scene line 3
6.20-7.00  Target word line
7.00-10.00 Word card freeze
7.05       Slow target word
8.55       Slow target word again
```

Adjust timings to the generated voice durations. Keep the word card visible for at least `2s`.

## Subtitle Style

Middle dialogue should feel like subtitles, not product cards:

- White or warm-white text.
- Subtle dark stroke and blur shadow.
- No A/B speaker labels.
- No heavy dark box behind dialogue.
- Keep subtitles low enough to avoid faces and core action.

Use `scripts/render_light_overlays.py` for reusable subtitle and word-card PNGs.

## Word Card

The final word card should include:

```text
Today's word
TARGET WORD
pronounce: readable ASCII pronunciation
IPA: /.../
Chinese meaning
short English meaning
```

For reliability, always include an ASCII pronunciation line, even if IPA is present. Example:

```text
OVERWHELMED
pronounce: oh-ver-WELMD
IPA: /ˌoʊvərˈwelmd/
事情多到喘不过气
too much at once
```

## External English TTS Defaults

Choose voice casting from the scene instead of always defaulting to two men.

Default pairs:

```text
male/male:
  Antoni-style: warm young adult male
  Josh-style:   conversational young adult male

male/female:
  Antoni-style: warm young adult male
  Elli-style:   bright natural young adult female

female/female:
  Elli-style:   bright natural young adult female
  Rachel-style: calm adult female
```

Use `male/male` for roommate, classmate, office-buddy, or deadpan comedy scenes. Use `male/female` when the scene is a couple, interviewer/candidate, teacher/student, barista/customer, or any everyday mixed dialogue. Use `female/female` for friends, coworkers, roommates, or emotional/support scenes. Elli is the default female voice; Rachel is the backup.

If the user specifies gender, follow it. If not specified, choose the pair that best fits the scene; avoid using `male/male` as a hard default for every word.

Generate each line separately so timing can be repaired locally. Example:

```bash
python3 <external-english-tts-provider>/synthesize.py \
  --text "How's your Monday going?" \
  --voice "warm-young-adult-male" \
  --output audio/line01_antoni.mp3
```

For male/female scenes, keep filenames explicit so later mix timing is clear:

```text
audio/line01_antoni.mp3
audio/line02_elli.mp3
audio/line03_antoni.mp3
audio/line04_elli_target_word.mp3
```

For final word reinforcement, reuse the same word audio twice when possible instead of spending another TTS call.

## Local Composition

1. Render subtitle/word-card PNG overlays.
2. Mix line audio into a single AAC/M4A track with ambient noise.
3. Overlay PNGs onto the raw video.
4. If the ending needs more time, extend the final frame with `tpad=stop_mode=clone`.
5. Export the final upload MP4.

Useful scripts:

```bash
python3 scripts/render_light_overlays.py --help
python3 scripts/mix_dialogue_audio.py --help
python3 scripts/extend_final_frame.py --help
```

## Verification

Always verify final deliverables:

```bash
ffprobe -hide_banner -v error \
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -show_entries format=duration,size \
  -of json final/video.mp4

ffmpeg -hide_banner -i final/video.mp4 -af volumedetect -f null -
```

Pass criteria:

- Final MP4 is `720x1280` or requested vertical size.
- Video stream is H.264, audio stream is AAC.
- FPS is `24` unless intentionally changed.
- Audio is stereo `44100Hz` or compatible.
- Peak volume is around `-3dB` and does not clip.
- Middle subtitles do not cover faces or key action.
- Final word card pronunciation is readable.

## Example Reference

The first proven example is:

```text
examples/word-theater-output
```

Use it as a style and timing reference, not as a hard-coded template.
