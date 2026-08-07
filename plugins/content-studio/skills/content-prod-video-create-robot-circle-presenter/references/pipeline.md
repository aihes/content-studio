# TTS, Rhubarb, and Remotion Pipeline

## 1. Generate a Voice Master

Keep credentials in `~/.config/content-studio/volcengine-tts.env`. Do not add them to a production or Skill.

```bash
<plugin-root>/bin/content-studio run \
  content-prod-voice-doubao-tts-generation synthesize-volcengine-tts.py -- \
  --text-file audio/voiceover.txt \
  --output audio/voiceover-enhanced.wav \
  --resource-id seed-tts-2.0 \
  --voice zh_female_xiaohe_uranus_bigtts \
  --model seed-tts-2.0-standard \
  --speed 1.0 \
  --sample-rate 44100 \
  --format wav \
  --mastering-preset enhanced
```

Use only a voice the user owns or is authorized to use. Lip-sync must use the exact final mastered narration that Remotion plays.

## 2. Generate Phonetic Mouth Cues

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-create-robot-circle-presenter generate_mouth_cues.py -- \
  --audio audio/voiceover-enhanced.wav \
  --output src/data/robot-mouth-cues.json
```

Rhubarb resolution order is `--rhubarb-bin`, `RHUBARB_BIN`, then `rhubarb` on `PATH`. This public Skill performs no implicit remote execution.

## 3. Initialize a Production

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-create-robot-circle-presenter init_robot_presenter.py -- \
  /absolute/path/to/production
```

It installs only missing files under `src/components/` and `public/robot-presenter/`; re-running never overwrites user edits.

## 4. Compose in Remotion

```tsx
import {Audio} from '@remotion/media';
import {AbsoluteFill, staticFile} from 'remotion';
import cues from './data/robot-mouth-cues.json';
import {RobotCirclePresenter} from './components/RobotCirclePresenter';

export const Tutorial = () => (
  <AbsoluteFill>
    <MainLesson />
    <Audio src={staticFile('audio/voiceover-enhanced.wav')} />
    <RobotCirclePresenter cues={cues.mouthCues} />
  </AbsoluteFill>
);
```

For delayed narration, put audio and presenter in the same `<Sequence>` or pass the same absolute start frame. Never derive mouth timing from audio events.

## 5. Preview and Validate

```bash
<plugin-root>/bin/content-studio run \
  content-prod-video-create-robot-circle-presenter build_preview.py -- \
  --audio audio/voiceover-enhanced.wav \
  --cues src/data/robot-mouth-cues.json \
  --output reports/robot-presenter-preview
```

Review several cue changes at output size. If the robot jitters, confirm that the component imports one fixed base image and has no whole-frame sprite switching.
