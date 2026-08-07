# Quality Gates

## Gate 1: research

Require:

- `topic-brief.md`
- `evidence-map.md`
- all five topic scores
- score total at least 20/25
- evidence quality at least 4/5
- no substantive evidence row left `blocked`

Run:

```bash
python scripts/validate_production.py /absolute/production --stage research
```

## Gate 2: preproduction

Require Gate 1 plus:

- final-draft `voiceover.txt`
- `shot-plan.md`
- at least three representative keyframe images
- `qualityGates.preproductionApproved: true`

Review the hook frame, the densest evidence frame, and the closing framework frame at output size.

## Gate 3: delivery

Require Gate 2 plus:

- H.264, 1080×1920, 30 fps, yuv420p, BT.709
- AAC audio when narration is expected
- duration from 45–90 seconds
- final SRT derived from final narration
- vertical and 4:3 covers
- at least eight distributed encoded frames
- `ffprobe` inspection and a successful full decode
- first-pass and final Gemini review files

Technical commands:

```bash
ffprobe -v error -show_streams -show_format -of json out/final.mp4
ffmpeg -v error -i out/final.mp4 -f null -
```

Set `qualityGates.technicalVerified` only after these commands and frame inspection actually pass.

## Gemini two-pass review

Run the installed reviewer against the rendered MP4:

```bash
python3 /path/to/aidp-video-recognition/scripts/review_video.py \
  /absolute/production/out/final.mp4 \
  --model gemini-2.5-pro \
  --prompt-file /absolute/production/review/review-prompt.md \
  --max-tokens 4096 \
  --output /absolute/production/review/gemini-first-pass.json
```

Fix every blocking issue, render a new final MP4, and run the same command again with the final-gate prompt. Normalize the final result into `review/gemini-final.json`:

```json
{
  "model": "gemini-2.5-pro-priority",
  "verdict": "通过",
  "scores": {
    "hook": 8,
    "credibility": 8,
    "informationDensity": 8,
    "mobileReadability": 8,
    "visualFinish": 8
  },
  "blockingIssues": [],
  "reviewedAt": "2026-07-24T12:00:00+08:00",
  "sourceReview": "review/gemini-final-raw.json"
}
```

Delivery fails if any score is below 8, the verdict is not exactly `通过`, or `blockingIssues` is non-empty.

## Gate 4: publish

Require Gate 3 plus:

- complete platform package
- `workflow.publishRequested: true`
- explicit user upload request
- no credentials, private identifiers, or cloned-voice IDs in files intended for sharing

Quality approval does not imply upload permission.
