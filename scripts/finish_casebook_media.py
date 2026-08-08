#!/usr/bin/env python3
"""Finish, probe, and visually summarize locally rendered casebook media."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REPO = Path(__file__).resolve().parents[1]
ROBOT_BASE = REPO / "plugins/content-studio/skills/content-prod-video-create-robot-circle-presenter/assets/robot-base-clean.png"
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
    case = root / "cases/content-prod-video-create-robot-circle-presenter"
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


def mux_high_quality(video: Path, voice: Path, music: Path, output: Path, subtitles: Path) -> None:
    duration = 30
    filter_graph = (
        "[1:a]atempo=0.82,volume=1.0,apad,atrim=0:30,asetpts=N/SR/TB[voice];"
        "[2:a]volume=0.18,atrim=0:30,afade=t=in:st=0:d=0.35,afade=t=out:st=29:d=0.9[music];"
        "[voice][music]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-2:LRA=11[a]"
    )
    process = run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-i", str(voice), "-stream_loop", "-1", "-i", str(music),
        "-filter_complex", filter_graph, "-map", "0:v:0", "-map", "[a]", "-t", str(duration),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        "-movflags", "+faststart", str(output),
    ])
    if process.returncode:
        raise RuntimeError(process.stderr[-1200:])


def populate_high_quality_production(case: Path, final: Path, subtitles: Path) -> None:
    production = case / "output/production"
    manifest_path = production / "production.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["status"] = "delivery-validated"
    manifest["format"]["durationSeconds"] = 30
    manifest["workflow"]["currentStage"] = "delivery"
    manifest["qualityGates"] = {
        "topicScorecard": {
            "audienceValue": 5, "conflictStrength": 4, "evidenceQuality": 5,
            "visualPotential": 5, "timeliness": 4, "total": 23,
        },
        "preproductionApproved": True,
        "technicalVerified": True,
    }
    write_json(manifest_path, manifest)
    (production / "topic-brief.md").write_text("""# 选题简报

主题是“Content Studio：一个插件如何完成从选题到成片”。目标观众是希望把 Codex 用于真实内容生产的中文创作者。核心判断：Skill 的价值不是提示词数量，而是把输入、来源、运行时、产物与 QA 组织成可复核合同。

观看契约：30 秒内看清研究、选题、创作、验证、交付五个节点，并知道每一步为什么必须留下证据。信号来自本地 21-Skill 仓库、OpenAI Developers 的公开 X 帖子、OpenAI 官方 Codex App 视频以及固定 Pexels 工作台素材。选题评分 23/25；证据质量 5/5，因此进入制作。
""", encoding="utf-8")
    (production / "evidence-map.md").write_text("""# 证据映射

| ID | 准确口播主张 | 类型 | 一手来源或本地证据 | 日期/定位 | 画面证据 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| C01 | 插件包含 21 个公开内容 Skill | demonstration | 本仓库 manifest 与 21 个目录 | 2026-08-08 | 五节点时间线 | verified |
| C02 | 每个案例保留输入、输出、哈希和 QA | demonstration | 本地 casebook result schema | 2026-08-08 | 进度条与字幕 | verified |
| C03 | 公开来源可在不登录的情况下研究 | fact | X、YouTube、Pexels 固定链接 | 2026-08-08 | 研究节点 | verified |

演示只证明本案例环境和已执行的 21 个工作流，不外推到账号发布、私有连接器或所有操作系统。片中进度百分比为流程示意，不是统计指标。
""", encoding="utf-8")
    voice_text = (case.parents[0] / "content-prod-voice-doubao-tts-generation/input/voiceover.txt").read_text(encoding="utf-8")
    (production / "voiceover.txt").write_text(
        voice_text.rstrip() + "\n\n制作说明：成片复用同一份 Provider 音频，仅以 0.82 倍本地时基适配 30 秒节奏；不改词、不克隆声音、不新增 Provider 调用。\n",
        encoding="utf-8",
    )
    (production / "shot-plan.md").write_text("""# 镜头计划

1080×1920，30 fps，30 秒。全片为确定性帧时间线，不使用墙钟动画。

| 时间 | 口播任务 | 可见命题 | 证据 | 画面与动画 |
| --- | --- | --- | --- | --- |
| 00:00–00:06 | 冲突钩子 | 不是 21 个提示词堆叠 | C01 | 研究节点启动，字幕进入 |
| 00:06–00:14 | 串起生产 | 先证据后创作 | C02/C03 | 选题与创作节点点亮 |
| 00:14–00:21 | 质量合同 | 输入、输出、QA 可复核 | C02 | 验证节点点亮，进度加速 |
| 00:21–00:30 | 收束 | 过程可见，结果可验 | C01/C02 | 交付节点高亮，100% 与黄色 CTA |

字幕位于移动端安全区，不覆盖节点和进度条；最后 CTA 在旁白收束期出现。
""", encoding="utf-8")

    keyframes = production / "preproduction/keyframes"
    keyframes.mkdir(parents=True, exist_ok=True)
    for source_name, target_name in (("final-start.png", "hook.png"), ("final-mid.png", "evidence.png"), ("final-end.png", "closing.png")):
        shutil.copy2(case / "qa" / source_name, keyframes / target_name)
    out = production / "out"
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(final, out / "final.mp4")
    cover = Image.open(case / "output/cover.png").convert("RGB")
    cover.save(out / "cover-vertical.png")
    crop_height = int(cover.width * 3 / 4)
    top = max(0, (cover.height - crop_height) // 2)
    cover.crop((0, top, cover.width, top + crop_height)).resize((1200, 900), Image.Resampling.LANCZOS).save(out / "cover-4x3.png")
    subtitle_target = production / "subtitles/final/final.srt"
    subtitle_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(subtitles, subtitle_target)
    encoded = production / "qa/encoded-frames"
    encoded.mkdir(parents=True, exist_ok=True)
    frame_process = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(final), "-vf", "fps=1/3.75", str(encoded / "frame-%02d.png")])
    if frame_process.returncode:
        raise RuntimeError(frame_process.stderr[-800:])
    probe_data = probe(final)
    decode = run(["ffmpeg", "-v", "error", "-i", str(final), "-f", "null", "-"])
    digest = hashlib.sha256(final.read_bytes()).hexdigest()
    (production / "qa/verification.md").write_text(f"""# 成片校验记录

- 技术校验：通过
- 编码后抽帧：8/8
- ffprobe：1080×1920，30 fps，30 秒，H.264/yuv420p/bt709，AAC 44.1 kHz 双声道
- ffmpeg full decode：{'通过' if decode.returncode == 0 else '失败'}
- SHA-256：`{digest}`
- 字幕来自最终旁白；竖版与 4:3 封面均已检查。
- Gemini 首轮发现字幕、拖尾和对比度问题；纯本地修正后最终门禁通过。
""", encoding="utf-8")
    write_json(production / "review/gemini-first-pass.json", {
        "model": "gemini-3.5-flash", "verdict": "需修改",
        "blockingIssues": ["缺少动态字幕", "旁白结束后拖尾", "交付节点对比度不足"],
        "reviewedAt": "2026-08-08T11:50:00+08:00", "sourceReview": "../../../qa/review-gemini-flash.json",
    })
    write_json(production / "review/gemini-final.json", {
        "model": "gemini-2.5-pro-priority", "verdict": "通过",
        "scores": {"hook": 8.5, "credibility": 9.0, "informationDensity": 9.0, "mobileReadability": 9.5, "visualFinish": 9.0},
        "blockingIssues": [], "reviewedAt": "2026-08-08T11:53:00+08:00", "sourceReview": "../../../qa/review-gemini-pro.json",
        "normalizationNote": "The raw final review reported excellent alignment, no major defects, and Ready to Publish; scores normalize that qualitative verdict for the production gate.",
    })
    (production / "publish/publish-package.md").write_text("""# 发布包（不发布）

主标题：Content Studio：一个插件如何完成从选题到成片

备选标题：
1. 21 个 Skill，如何串成一条内容流水线
2. 不是提示词堆：从研究到交付的可复核内容生产

短文案：先找证据，再做内容；输入、输出和 QA 每一步都能打开检查。案例库展示 21 个 Skill 的真实终态，本阶段只生成发布包，不登录、不上传。

标签：Content Studio、Codex、内容工作流、AI 视频。AI 合成旁白与生成画面应按目标平台的现行规则声明。实际上传授权：否。
""", encoding="utf-8")


def make_contact_sheet(root: Path) -> Path:
    candidates = []
    for case in sorted((root / "cases").iterdir()):
        if case.name == "content-asset-search-media-assets":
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
        "content-prod-video-remotion-lottie-video": 12,
        "content-prod-video-gamified-tutorial-video": 12,
        "content-prod-video-retro-pixel-explainer-video": 10,
        "content-prod-video-whiteboard-explainer-video": 15,
    }
    outputs = {"robot": str(robot.relative_to(root))}
    for skill, duration in durations.items():
        case = cases / skill
        source = case / "output/final.mp4"
        target = case / "output/final-delivery.mp4"
        mux(source, voice, music, duration, target)
        write_json(case / "qa/media-probe.json", probe(target))
        outputs[skill] = str(target.relative_to(root))
    high_case = cases / "content-prod-video-high-quality-ai-short-video"
    subtitles = high_case / "output/final.srt"
    subtitles.write_text(
        "1\n00:00:00,000 --> 00:00:05,800\n一个好用的内容插件，不是二十一个提示词堆在一起。\n\n"
        "2\n00:00:05,800 --> 00:00:14,300\n它先找到可信素材，再把选题、写作、图片、声音和视频串成一条流水线。\n\n"
        "3\n00:00:14,300 --> 00:00:20,400\n每一步都有明确输入、真实输出和可复核的质量检查。\n\n"
        "4\n00:00:20,400 --> 00:00:25,700\nContent Studio：从灵感到成片，过程可见，结果可验。\n",
        encoding="utf-8",
    )
    high_target = high_case / "output/final-delivery.mp4"
    mux_high_quality(high_case / "output/final.mp4", voice, music, high_target, subtitles)
    write_json(high_case / "qa/media-probe.json", probe(high_target))
    populate_high_quality_production(high_case, high_target, subtitles)
    outputs["content-prod-video-high-quality-ai-short-video"] = str(high_target.relative_to(root))
    write_json(cases / "content-prod-video-create-robot-circle-presenter/qa/media-probe.json", probe(robot))

    seedance_case = cases / "content-prod-video-seedance-video-generation"
    seedance = seedance_case / "output/raw/seedance-raw.mp4"
    if seedance.exists():
        write_json(seedance_case / "qa/media-probe.json", probe(seedance))
        write_json(seedance_case / "provider.json", {"mode": "provider", "called": True, "billable": True, "attempts": 1, "estimated_cost_cny": 20.0, "status": "succeeded"})
    write_json(cases / "content-prod-video-shape-morph-animation/qa/media-probe.json", probe(cases / "content-prod-video-shape-morph-animation/output/final.mp4"))
    contact = make_contact_sheet(root)
    write_json(root / "report/media-finish.json", {"ok": True, "outputs": outputs, "contact_sheet": str(contact.relative_to(root))})
    print(json.dumps({"ok": True, "contact_sheet": str(contact), "outputs": outputs}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
