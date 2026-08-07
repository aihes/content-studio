# Voice Mastering Presets

## Selection

| Preset | CLI value | Use it for | Music |
|---|---|---|---|
| ③ Enhanced | `enhanced` | Default short-video narration and information-dense explainers | None |
| ⑤ Quiet bed | `quiet-bed` | Introspective, historical, or atmospheric narration that benefits from a subtle bed | `-24 dB` default, ducked by voice |

Use ③ when unsure. A music bed can reduce intelligibility, so ⑤ is opt-in and must receive an explicit `--bed` file. Paid or licensed music must already be authorized for the production.

## Processing Graph

Both presets process voice in this order:

1. High-pass at 80 Hz.
2. Cut 220 Hz by 3 dB to reduce muddiness.
3. Boost 3.2 kHz by 3 dB for presence.
4. Boost 10 kHz by 2 dB for air.
5. Compress at `-20 dB`, ratio `3:1`, attack `10 ms`, release `150 ms`, makeup `2 dB`.
6. Use a 5.5 kHz sidechain detector for post-compression de-essing.
7. Run two-pass loudness normalization to `-16 LUFS`, `-1.5 dBTP`, `11 LU LRA`.
8. Apply a non-normalizing safety limiter. `level=false` is intentional: the limiter must not raise the signal after loudness normalization.

Preset ⑤ additionally:

1. Cuts the bed around 2.5 kHz and 1 kHz to make room for speech.
2. Ducks the bed from the processed voice with a `4:1` sidechain compressor.
3. Sets the bed base level to `-24 dB`.
4. Mixes with `duration=first`, so the result ends with the narration.

## One-Step Synthesis Options

- `--mastering-preset none|enhanced|quiet-bed`
- `--bed PATH`: required only for `quiet-bed`.
- `--mastering-lufs -16`
- `--mastering-true-peak -1.5`
- `--bed-gain-db -24`
- `--raw-output PATH`: retain the raw Doubao response for A/B comparison.

The synthesis format describes the raw API response. The final codec is inferred from `--output`; use `.wav` for the mastered intermediate.

## Master An Existing File

Preset ③:

```bash
python3 scripts/voice_mastering.py \
  audio/voiceover-raw.mp3 audio/voiceover-enhanced.wav \
  --preset enhanced
```

Preset ⑤:

```bash
python3 scripts/voice_mastering.py \
  audio/voiceover-raw.mp3 audio/voiceover-quiet-bed.wav \
  --preset quiet-bed \
  --bed public/audio/bgm.wav \
  --bed-gain-db -24
```

Both commands emit JSON with the final measured loudness. A failed FFmpeg pass returns non-zero and must stop the render pipeline.

## Safe Tuning

- Keep `-16 LUFS / -1.5 dBTP` for the normal social-video intermediate.
- Move the bed from `-24` to `-28 dB` if it competes with speech.
- Move it toward `-20 dB` only when atmosphere is intentionally prominent and speech remains clear.
- Do not casually change the EQ bands, compressor ratios, or de-esser detector. Re-run A/B review if those values change.
