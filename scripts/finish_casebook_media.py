#!/usr/bin/env python3
"""Finish, probe, and visually summarize locally rendered casebook media."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REPO = Path(__file__).resolve().parents[1]
ROBOT_BASE = REPO / "plugins/content-studio/skills/content-prod-video-add-robot-presenter-overlay/assets/robot-base-clean.png"
FONT_PATHS = (Path("/System/Library/Fonts/PingFang.ttc"), Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"))


def font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_PATHS:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def probe(path: Path) -> dict:
    process = run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,pix_fmt",
        "-show_entries", "format=duration,size,format_name", "-of", "json", str(path),
    ])
    if process.returncode:
        return {"ok": False, "error": process.stderr.strip()[-600:]}
    value = json.loads(process.stdout)
    value["ok"] = True
    return value


def loudness(path: Path) -> dict:
    process = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"])
    values = {}
    for line in process.stderr.splitlines():
        if "mean_volume:" in line:
            values["mean_volume_db"] = line.split("mean_volume:", 1)[1].strip().split()[0]
        if "max_volume:" in line:
            values["max_volume_db"] = line.split("max_volume:", 1)[1].strip().split()[0]
    values["ok"] = process.returncode == 0
    return values


def encode_frames(frames: list[Image.Image], output: Path, fps: int = 10) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="content-studio-robot-") as temp:
        temp_dir = Path(temp)
        for index, frame in enumerate(frames):
            frame.save(temp_dir / f"frame-{index:04d}.png")
        process = run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(fps),
            "-i", str(temp_dir / "frame-%04d.png"), "-r", "30", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
        ])
        if process.returncode:
            raise RuntimeError(process.stderr[-800:])


def cue_at(cues: list[dict], second: float) -> str:
    for cue in cues:
        if float(cue.get("start", 0)) <= second < float(cue.get("end", 0)):
            return str(cue.get("value", "X"))
    return "X"


def mouth(draw: ImageDraw.ImageDraw, center: tuple[int, int], cue: str) -> None:
    x, y = center
    color = "#67E8F9"
    shapes = {
        "A": (-28, -6, 28, 6), "B": (-23, -12, 23, 12), "C": (-21, -18, 21, 18),
        "D": (-17, -22, 17, 22), "E": (-31, -15, 31, 15), "F": (-27, -10, 27, 10),
        "G": (-18, -14, 18, 14), "H": (-12, -17, 12, 17), "X": (-24, -3, 24, 3),
    }
    dx1, dy1, dx2, dy2 = shapes.get(cue, shapes["X"])
    if cue == "X":
        draw.rounded_rectangle((x + dx1, y + dy1, x + dx2, y + dy2), radius=3, fill=color)
    else:
        draw.ellipse((x + dx1, y + dy1, x + dx2, y + dy2), outline=color, width=5, fill="#071217")


def build_robot(root: Path, voice: Path) -> Path:
    case = root / "cases/content-prod-video-add-robot-presenter-overlay"
    cues_data = json.loads((case / "output/mouth-cues.json").read_text(encoding="utf-8"))
    cues = cues_data.get("mouthCues", cues_data.get("mouth_cues", []))
    base = Image.open(ROBOT_BASE).convert("RGBA")
    base.thumbnail((304, 304), Image.Resampling.LANCZOS)
    frames = []
    for index in range(80):
        second = index / 10
        frame = Image.new("RGB", (1280, 720), "#0B1118")
        draw = ImageDraw.Draw(frame)
        draw.text((70, 72), "CONTENT STUDIO / ROBOT PRESENTER", font=font(26), fill="#68D5FF")
        draw.text((70, 132), "固定角色，只让嘴型随旁白变化", font=font(48), fill="#F7F5EF")
        draw.rounded_rectangle((70, 250, 760, 520), radius=34, fill="#121D29", outline="#2D6CDF", width=3)
        draw.text((110, 300), "Rhubarb A–H / X", font=font(34), fill="#E05C3E")
        draw.text((110, 370), f"ACTIVE CUE  {cue_at(cues, second)}", font=font(42), fill="#FFFFFF")
        draw.text((110, 445), f"FRAME {index * 3:04d} · {second:04.1f}s", font=font(24), fill="#AAB6C3")
        bubble = Image.new("RGBA", (344, 344), (0, 0, 0, 0))
        bubble_draw = ImageDraw.Draw(bubble)
        bubble_draw.ellipse((4, 4, 340, 340), fill="#F8F5ED", outline="#68D5FF", width=8)
        robot_x = (344 - base.width) // 2
        robot_y = (344 - base.height) // 2 + 15
        bubble.alpha_composite(base, (robot_x, robot_y))
        mouth_draw = ImageDraw.Draw(bubble)
        mouth(mouth_draw, (172, 188), cue_at(cues, second))
        frame.paste(bubble, (880, 330), bubble)
        frames.append(frame)
    video_only = case / "output/robot-presenter-video-only.mp4"
    encode_frames(frames, video_only)
    frames[0].save(case / "qa/robot-start.png")
    frames[40].save(case / "qa/robot-mid.png")
    frames[-1].save(case / "qa/robot-end.png")
    final = case / "output/robot-presenter-8s.mp4"
    process = run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_only), "-i", str(voice),
        "-t", "8", "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart", str(final),
    ])
    if process.returncode:
        raise RuntimeError(process.stderr[-800:])
    write_json(case / "provider.json", {"mode": "local-rhubarb", "called": False, "billable": False, "attempts": 0, "estimated_cost_cny": 0.0})
    return final


def mux(video: Path, voice: Path, music: Path, duration: float, output: Path) -> None:
    fade_start = max(0.0, duration - 1.0)
    filter_graph = (
        f"[1:a]volume=1.0,apad,atrim=0:{duration},asetpts=N/SR/TB[voice];"
        f"[2:a]volume=0.18,atrim=0:{duration},afade=t=in:st=0:d=0.35,afade=t=out:st={fade_start}:d=0.9[music];"
        "[voice][music]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-2:LRA=11[a]"
    )
    process = run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-i", str(voice), "-stream_loop", "-1",
        "-i", str(music), "-filter_complex", filter_graph, "-map", "0:v:0", "-map", "[a]", "-t", str(duration),
        "-c:v", "copy", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k", "-movflags", "+faststart", str(output),
    ])
    if process.returncode:
        raise RuntimeError(process.stderr[-1000:])


def make_contact_sheet(root: Path) -> Path:
    candidates = []
    for case in sorted((root / "cases").iterdir()):
        if case.name == "content-asset-licensed-media-finder":
            selected_video = case / "output/selected-pexels/pexels-6177796.mp4"
            if selected_video.is_file():
                contact_frame = root / "report/contact-frames/pexels-6177796.jpg"
                contact_frame.parent.mkdir(parents=True, exist_ok=True)
                process = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", "4", "-i", str(selected_video), "-frames:v", "1", str(contact_frame)])
                if process.returncode == 0:
                    candidates.append((case.name, contact_frame))
                    continue
        images = sorted(
            path for path in case.rglob("*")
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        )
        if images:
            preferred = next(
                (
                    path for token in ("contact-sheet", "-mid", "seedance-mid", "frame_00003", "01-card", "cover")
                    for path in images if token in path.name
                ),
                images[len(images) // 2],
            )
            candidates.append((case.name, preferred))
    cell_w, cell_h = 360, 250
    cols = 3
    rows = math.ceil(len(candidates) / cols)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "#10151C")
    draw = ImageDraw.Draw(sheet)
    for index, (label, path) in enumerate(candidates):
        image = Image.open(path).convert("RGB")
        image.thumbnail((cell_w - 24, cell_h - 60), Image.Resampling.LANCZOS)
        x = (index % cols) * cell_w + (cell_w - image.width) // 2
        y = (index // cols) * cell_h + 10
        sheet.paste(image, (x, y))
        draw.text(((index % cols) * cell_w + 12, (index // cols) * cell_h + cell_h - 42), label.replace("content-", ""), font=font(15), fill="#F6F2E8")
    output = root / "report/contact-sheet.webp"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, "WEBP", quality=82, method=6)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--contact-only", action="store_true")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if args.contact_only:
        contact = make_contact_sheet(root)
        print(json.dumps({"ok": True, "contact_sheet": str(contact)}, ensure_ascii=False, indent=2))
        return 0
    cases = root / "cases"
    voice_case = cases / "content-prod-voice-doubao-tts-generation"
    music_case = cases / "content-prod-music-doubao-music-generation"
    voice = voice_case / "output/voiceover-master.wav"
    music = next((music_case / "output").glob("doubao-bgm-*.wav"))

    mp3 = voice_case / "output/voiceover-master.mp3"
    process = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(voice), "-c:a", "libmp3lame", "-q:a", "2", str(mp3)])
    if process.returncode:
        raise RuntimeError(process.stderr[-800:])
    write_json(voice_case / "qa/audio-report.json", {"wav": probe(voice), "mp3": probe(mp3), "loudness": loudness(voice)})
    write_json(music_case / "qa/audio-report.json", {"wav": probe(music), "loudness": loudness(music)})
    write_json(voice_case / "provider.json", {"mode": "provider", "called": True, "billable": True, "attempts": 1, "estimated_cost_cny": 1.0, "status": "succeeded"})
    write_json(music_case / "provider.json", {"mode": "provider", "called": True, "billable": True, "attempts": 1, "estimated_cost_cny": 5.0, "status": "succeeded"})

    robot = build_robot(root, voice)
    durations = {
        "content-prod-video-compose-remotion-video": 12,
        "content-prod-video-create-gamified-tutorial": 12,
        "content-prod-video-create-retro-pixel-explainer": 10,
        "content-prod-video-create-whiteboard-explainer": 15,
    }
    outputs = {"robot": str(robot.relative_to(root))}
    for skill, duration in durations.items():
        case = cases / skill
        source = case / "output/final.mp4"
        target = case / "output/final-delivery.mp4"
        mux(source, voice, music, duration, target)
        write_json(case / "qa/media-probe.json", probe(target))
        outputs[skill] = str(target.relative_to(root))
    write_json(cases / "content-prod-video-add-robot-presenter-overlay/qa/media-probe.json", probe(robot))

    seedance_case = cases / "content-prod-video-generate-seedance-shot"
    seedance = seedance_case / "output/raw/seedance-raw.mp4"
    if seedance.exists():
        write_json(seedance_case / "qa/media-probe.json", probe(seedance))
        write_json(seedance_case / "provider.json", {"mode": "provider", "called": True, "billable": True, "attempts": 1, "estimated_cost_cny": 20.0, "status": "succeeded"})
    write_json(cases / "content-prod-video-create-shape-morph-effect/qa/media-probe.json", probe(cases / "content-prod-video-create-shape-morph-effect/output/final.mp4"))
    contact = make_contact_sheet(root)
    write_json(root / "report/media-finish.json", {"ok": True, "outputs": outputs, "contact_sheet": str(contact.relative_to(root))})
    print(json.dumps({"ok": True, "contact_sheet": str(contact), "outputs": outputs}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
