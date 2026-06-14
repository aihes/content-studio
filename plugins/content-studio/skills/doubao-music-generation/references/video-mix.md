# Video Mix Reference

Use these templates after generating Doubao pure BGM.

## Clear BGM Under Narration

This keeps music clearly audible and avoids sidechain suppression.

```bash
/opt/homebrew/bin/ffmpeg -y \
  -i frames/visual-only.mp4 \
  -i audio/voiceover.mp3 \
  -i audio/doubao-bgm.wav \
  -filter_complex "[1:a]volume=0.96,adelay=350|350,apad,atrim=0:29.042,asetpts=N/SR/TB[voice];[2:a]volume=0.45,atrim=0:29.042,afade=t=in:st=0:d=0.35,afade=t=out:st=28.1:d=0.9[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=0,volume=1.0[mix];[mix]loudnorm=I=-16:TP=-2:LRA=11[a]" \
  -map 0:v -map "[a]" \
  -c:v copy -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart \
  -t 29.042 \
  final/video-music-clear-xhs.mp4
```

## Subtle BGM Under Narration

Use this when the music should be only a soft bed. Avoid if the user already complained that music is not audible.

```bash
/opt/homebrew/bin/ffmpeg -y \
  -i frames/visual-only.mp4 \
  -i audio/voiceover.mp3 \
  -i audio/doubao-bgm.wav \
  -filter_complex "[1:a]volume=1.04,adelay=350|350,apad,atrim=0:29.042,asetpts=N/SR/TB[voice];[2:a]volume=0.18,atrim=0:29.042,afade=t=in:st=0:d=0.35,afade=t=out:st=28.1:d=0.9[music];[voice][music]amix=inputs=2:duration=first:dropout_transition=0,volume=1.0[mix];[mix]loudnorm=I=-16:TP=-2:LRA=11[a]" \
  -map 0:v -map "[a]" \
  -c:v copy -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart \
  -t 29.042 \
  final/video-music-subtle-xhs.mp4
```

## Checks

```bash
/opt/homebrew/bin/ffprobe -v error \
  -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -show_entries format=duration,size \
  -of json final/video-music-clear-xhs.mp4

/opt/homebrew/bin/ffmpeg -hide_banner -nostats \
  -i final/video-music-clear-xhs.mp4 \
  -af volumedetect \
  -f null -
```

Target for social-video upload:

- Video: H.264, 1080x1920, 24/30fps.
- Audio: AAC, 44100Hz, stereo.
- Peak: below about `-2dB`; `-5dB` is a safe practical target.
