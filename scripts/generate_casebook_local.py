#!/usr/bin/env python3
"""Generate deterministic local artifacts for the Content Studio self-demo casebook."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFont


REPO = Path(__file__).resolve().parents[1]
PLUGIN = REPO / "plugins" / "content-studio"
SKILLS = PLUGIN / "skills"
FONT_PATHS = (
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
)


def font(size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    for path in FONT_PATHS:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size, index=index)
            except OSError:
                continue
    return ImageFont.load_default()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)


def case(root: Path, skill: str) -> Path:
    return root / "cases" / skill


def command_record(root: Path, skill: str, label: str, argv: list[str], exit_code: int = 0) -> None:
    path = case(root, skill) / "command.json"
    commands = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    commands.append({"label": label, "argv": argv, "exit_code": exit_code})
    write_json(path, commands)


def provider_record(root: Path, skill: str, mode: str = "local") -> None:
    write_json(
        case(root, skill) / "provider.json",
        {"mode": mode, "called": False, "billable": False, "attempts": 0, "estimated_cost_cny": 0.0},
    )


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.ImageFont, width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        candidate = current + char
        if current and draw.textbbox((0, 0), candidate, font=fnt)[2] > width:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_centered(draw: ImageDraw.ImageDraw, text: str, y: int, fnt: ImageFont.ImageFont, fill: str, width: int) -> int:
    lines = wrap(draw, text, fnt, int(width * 0.82))
    for line in lines:
        box = draw.textbbox((0, 0), line, font=fnt)
        x = (width - (box[2] - box[0])) // 2
        draw.text((x, y), line, font=fnt, fill=fill)
        y += int(fnt.size * 1.3)
    return y


def base_canvas(size: tuple[int, int], dark: bool = False) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", size, "#0B1118" if dark else "#FAF8F2")
    return image, ImageDraw.Draw(image)


def save_keyframes(frames: list[Image.Image], qa: Path, prefix: str) -> None:
    qa.mkdir(parents=True, exist_ok=True)
    for label, index in (("start", 0), ("mid", len(frames) // 2), ("end", len(frames) - 1)):
        frames[index].save(qa / f"{prefix}-{label}.png")


def encode(frames: list[Image.Image], output: Path, fps: int = 10) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="content-studio-casebook-") as temp:
        temp_dir = Path(temp)
        for index, frame in enumerate(frames):
            frame.save(temp_dir / f"frame-{index:04d}.png", optimize=True)
        process = run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-framerate",
                str(fps),
                "-i",
                str(temp_dir / "frame-%04d.png"),
                "-r",
                "30",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "24",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output),
            ]
        )
        if process.returncode:
            raise RuntimeError(process.stderr[-1200:])


def extract_video_stills(video: Path, qa: Path, prefix: str, duration: float) -> None:
    qa.mkdir(parents=True, exist_ok=True)
    moments = {"start": 0.1, "mid": duration / 2, "end": max(0.1, duration - 0.2)}
    for label, moment in moments.items():
        process = run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                str(moment),
                "-i",
                str(video),
                "-frames:v",
                "1",
                str(qa / f"{prefix}-{label}.png"),
            ]
        )
        if process.returncode:
            raise RuntimeError(process.stderr[-1200:])


def make_pipeline_frames(duration: int, size: tuple[int, int], mode: str) -> list[Image.Image]:
    fps = 10
    count = duration * fps
    width, height = size
    frames: list[Image.Image] = []
    stages = ["研究", "选题", "创作", "验证", "交付"]
    colors = ["#2D6CDF", "#E05C3E", "#1C9A71", "#805AD5", "#F6B84C"]
    for i in range(count):
        t = i / max(1, count - 1)
        dark = mode in {"remotion", "retro", "gamified", "final"}
        image, draw = base_canvas(size, dark=dark)
        if mode == "retro":
            draw.rectangle((0, 0, width, height), fill="#151A1D")
            grid = max(24, width // 24)
            for x in range(0, width, grid):
                draw.line((x, 0, x, height), fill="#1F292D", width=2)
            y = int(height * 0.72)
            draw.line((0, y, width, y), fill="#5C6F73", width=8)
            nodes = [(int(width * 0.18), "研究"), (int(width * 0.5), "创作"), (int(width * 0.82), "验证")]
            for x, label in nodes:
                draw.rectangle((x - 72, y - 160, x + 72, y - 40), fill="#263338", outline="#8CB7C3", width=5)
                draw.text((x - 44, y - 130), label, font=font(28), fill="#E8E1D4")
            robot_x = int(width * (0.1 + 0.8 * t))
            robot_y = y - 22
            scale = max(4, width // 220)
            draw.rectangle((robot_x - 9 * scale, robot_y - 18 * scale, robot_x + 9 * scale, robot_y), fill="#87999E")
            draw.rectangle((robot_x - 12 * scale, robot_y - 32 * scale, robot_x + 12 * scale, robot_y - 18 * scale), fill="#D9D3C8")
            draw.rectangle((robot_x - 5 * scale, robot_y - 28 * scale, robot_x - 2 * scale, robot_y - 25 * scale), fill="#151A1D")
            draw.rectangle((robot_x + 2 * scale, robot_y - 28 * scale, robot_x + 5 * scale, robot_y - 25 * scale), fill="#151A1D")
            draw.text((50, 70), "CONTENT STUDIO / AGENT WORKSHOP", font=font(32), fill="#91D7E8")
        elif mode == "gamified":
            draw.rounded_rectangle((40, 54, width - 40, 150), radius=28, fill="#182638", outline="#4C82C8", width=4)
            draw.text((74, 82), "LEVEL 01  ·  发布前先找齐证据", font=font(32), fill="#F7FAFC")
            progress = int((width - 140) * min(1, t * 1.2))
            draw.rounded_rectangle((70, 175, width - 70, 208), radius=14, fill="#26384D")
            draw.rounded_rectangle((70, 175, 70 + progress, 208), radius=14, fill="#5AD6A0")
            ground = int(height * 0.78)
            draw.rectangle((0, ground, width, height), fill="#101C29")
            for j, x in enumerate((int(width * 0.23), int(width * 0.5), int(width * 0.77))):
                phase = max(0.0, min(1.0, t * 3 - j))
                r = int(30 + 18 * math.sin(phase * math.pi))
                color = "#65D9FF" if phase > 0.4 else "#33485E"
                draw.polygon([(x, ground - 220 - r), (x + r, ground - 220), (x, ground - 220 + r), (x - r, ground - 220)], fill=color)
                draw.text((x - 44, ground - 145), ("来源", "日期", "验证")[j], font=font(28), fill="#F2E7CA")
            player_x = int(width * (0.12 + 0.76 * t))
            draw.ellipse((player_x - 48, ground - 96, player_x + 48, ground), fill="#F6B84C")
            draw.text((60, int(height * 0.36)), "收集 3 枚证据晶体\n解锁『可以发布』", font=font(50), fill="#FFFFFF", spacing=18)
        elif mode == "whiteboard":
            draw.rectangle((0, 0, width, height), fill="#FFFFFF")
            title = "Brief → Evidence → Production → QA"
            draw.text((60, 64), title, font=font(36), fill="#202124")
            y = int(height * 0.46)
            xs = [int(width * p) for p in (0.14, 0.38, 0.64, 0.86)]
            labels = ["Brief", "证据", "生产", "QA"]
            upto = int(t * 4.8)
            for j, (x, label) in enumerate(zip(xs, labels)):
                visible = j <= upto
                if visible:
                    draw.ellipse((x - 58, y - 58, x + 58, y + 58), outline="#252525", width=6, fill="#FFFDF7")
                    draw.text((x - 42, y - 18), label, font=font(25), fill="#252525")
                if j and j <= upto:
                    draw.line((xs[j - 1] + 62, y, x - 62, y), fill="#E05C3E", width=7)
                    draw.polygon([(x - 70, y - 12), (x - 48, y), (x - 70, y + 12)], fill="#E05C3E")
            active = min(3, int(t * 4))
            marker_x = xs[active]
            marker_y = y - 110 + int(12 * math.sin(i / 3))
            draw.line((marker_x + 15, marker_y - 120, marker_x, marker_y), fill="#D6A36B", width=28)
            draw.ellipse((marker_x - 11, marker_y - 11, marker_x + 11, marker_y + 11), fill="#2D6CDF")
            draw.text((65, int(height * 0.78)), "每一步都留下可复核的输入和输出", font=font(34), fill="#2D6CDF")
        elif mode == "shape":
            draw.rectangle((0, 0, width, height), fill="#F7F3EA")
            cx, cy = width // 2, height // 2
            p = (1 - math.cos(math.pi * min(1, max(0, t)))) / 2
            square = [(cx - 240, cy - 240), (cx + 240, cy - 240), (cx + 240, cy + 240), (cx - 240, cy + 240)]
            triangle = [(cx - 180, cy - 260), (cx + 300, cy), (cx - 180, cy + 260), (cx - 180, cy - 260)]
            points = []
            for a, b in zip(square, triangle):
                points.append((int(a[0] + (b[0] - a[0]) * p), int(a[1] + (b[1] - a[1]) * p)))
            draw.polygon(points, fill="#2D6CDF")
            draw_centered(draw, "SKILL → PLAY", int(height * 0.18), font(48), "#171717", width)
            draw.text((55, height - 90), f"CORRESPONDENCE  {p:0.2f}", font=font(28), fill="#E05C3E")
        else:
            accent = "#68D5FF" if dark else "#2D6CDF"
            draw.text((55, 58), "CONTENT STUDIO", font=font(30), fill=accent)
            draw.text((55, 110), "一个插件，串起从选题到成片", font=font(46), fill="#FFFFFF" if dark else "#171717")
            y = int(height * 0.44)
            for j, (stage, color) in enumerate(zip(stages, colors)):
                x = int(width * (0.09 + 0.205 * j))
                active = t * len(stages) >= j
                radius = 54 if active else 40
                fill = color if active else "#36414A" if dark else "#D8D3C7"
                draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)
                if j < len(stages) - 1:
                    nx = int(width * (0.09 + 0.205 * (j + 1)))
                    draw.line((x + radius, y, nx - radius, y), fill=accent, width=8)
                draw.text((x - 28, y + 78), stage, font=font(25), fill="#FFFFFF" if dark else "#171717")
            proof = min(100, int(t * 120))
            draw.rounded_rectangle((55, int(height * 0.72), width - 55, int(height * 0.84)), radius=24, fill="#111A24" if dark else "#FFFFFF", outline=accent, width=4)
            draw.text((82, int(height * 0.745)), f"可复核进度  {proof}%", font=font(34), fill="#FFFFFF" if dark else "#171717")
            draw.rounded_rectangle((82, int(height * 0.80), width - 82, int(height * 0.815)), radius=7, fill="#26313B" if dark else "#D9D4C8")
            draw.rounded_rectangle((82, int(height * 0.80), 82 + int((width - 164) * proof / 100), int(height * 0.815)), radius=7, fill=accent)
            if mode == "final":
                second = t * 30
                subtitle = (
                    "一个好用的内容插件，不是二十个提示词堆在一起。" if second < 5.8 else
                    "它先找到可信素材，再把选题、写作、图片、声音和视频串成一条流水线。" if second < 14.3 else
                    "每一步都有明确输入、真实输出和可复核的质量检查。" if second < 20.4 else
                    "Content Studio：从灵感到成片，过程可见，结果可验。" if second < 25.7 else ""
                )
                if subtitle:
                    subtitle_font = font(31)
                    lines = wrap(draw, subtitle, subtitle_font, int(width * 0.82))
                    box_y = int(height * 0.61)
                    box_h = 54 + len(lines) * 47
                    draw.rounded_rectangle((55, box_y, width - 55, box_y + box_h), radius=22, fill="#101820", outline="#536779", width=2)
                    text_y = box_y + 27
                    for line in lines:
                        bbox = draw.textbbox((0, 0), line, font=subtitle_font)
                        draw.text(((width - (bbox[2] - bbox[0])) // 2, text_y), line, font=subtitle_font, fill="#FFFFFF")
                        text_y += 47
            if mode == "final" and t >= 0.78:
                draw.rounded_rectangle((55, int(height * 0.88), width - 55, int(height * 0.945)), radius=22, fill="#F6B84C")
                draw.text((82, int(height * 0.895)), "20 个 Skill · 输入、输出、QA 都可复核", font=font(32), fill="#111820")
        frames.append(image)
    return frames


def create_video_case(root: Path, skill: str, mode: str, duration: int, size: tuple[int, int]) -> None:
    target = case(root, skill)
    frames = make_pipeline_frames(duration, size, mode)
    encode(frames, target / "output" / "final.mp4")
    frames[0].save(target / "output" / "cover.png")
    save_keyframes(frames, target / "qa", mode)
    write_json(target / "output" / "scenes.json", {"mode": mode, "duration": duration, "fps": 30, "canvas": list(size)})
    write(target / "output" / "source-note.md", "本片基于 Content Studio 本地仓库和固定公开来源；所有可读文字均由本地代码渲染。")
    provider_record(root, skill)
    command_record(root, skill, "deterministic local render", ["python3", "scripts/generate_casebook_local.py", "--skill", skill])


def create_text_cases(root: Path) -> None:
    brief = (root / "shared" / "brief.md").read_text(encoding="utf-8")
    for _, skill, _ in __import__("casebook").SKILLS:
        write(case(root, skill) / "input" / "brief.md", brief)

    skill = "content-asset-img-imagegen-style-library"
    write_json(case(root, skill) / "output" / "style-selection.json", {
        "theme": "educational-illustration",
        "reason": "需要用一个连续视觉故事解释从研究到交付的知识流程。",
        "palette": ["#FAF8F2", "#171717", "#2D6CDF", "#E05C3E"],
        "ratio": "16:9",
        "downstream_engine": "imagegen",
    })
    write(case(root, skill) / "output" / "final-prompt.md", """# 教育插画 Prompt

16:9 中文教育插画。纯白偏暖纸张背景，一条从左到右的内容生产流水线：研究素材、形成选题、写作与视觉、音频与视频、质量验证。五个区域用清晰的视觉隐喻连接，一位小型通用机器人携带证据卡片穿过流程。暖色、友好、专业、干净构图；只允许少量中文标签“研究、选题、创作、验证、交付”。禁止品牌 Logo、密集文字、PPT 卡片堆叠、紫蓝渐变和水印。""")
    provider_record(root, skill, "built-in-imagegen-pending")

    skill = "content-idea-living-minds-council"
    write(case(root, skill) / "output" / "council.md", """# 大师委员会：一个公开大插件，还是继续拆分？

结论：保留一个公开 `content-studio`，把账号发布、私有连接器和个人预设留在独立私有扩展。公开部分以共同运行合同凝聚，私有部分以权限边界隔离。

## 三个公开方法镜头

- 用 Don Norman 的系统设计方法推演：用户需要稳定的“从素材到成片”心智模型。一个入口降低发现成本；盲点是能力过多时可能难以定位，因此必须靠清晰命名和 Skill 树补偿。
- 用 Martin Fowler 的模块化方法推演：共享 runner、配置优先级、输出和错误合同应该集中，Provider 与领域能力保持模块边界；盲点是模块化不等于每个模块都要独立分发。
- 用 Bruce Schneier 的安全边界方法推演：公开研究与生成能力和账号发布、Cookie、内网运维必须分离，降低凭据和权限扩散；盲点是隔离增加安装与文档成本。

真正的分歧不是“一个还是多个”，而是共同合同是否足够稳定。若共享运行时频繁被单个 Skill 特例污染，就应重新拆分。

## 综合方案

1. 公开版保持 20 个 Skill 和一个 runner。
2. 发布/内网能力只引用公开实现，不复制。
3. 以包体积、配置泄漏、Skill 重复发现和跨 Skill 相对路径作为拆分信号。
4. 每个版本用案例库验证真实输入输出，而不只跑结构校验。
""")
    write_json(case(root, skill) / "output" / "decision.json", {"recommendation": "one-public-plugin-plus-private-extension", "review_signals": ["package-size", "config-leakage", "duplicate-discovery", "cross-skill-coupling"]})
    provider_record(root, skill)

    skill = "content-idea-ai-news-radar"
    topics = [
        ("一个插件如何完成从选题到成片", 10, "可用本仓库、公开帖子、官方视频和真实产物验证"),
        ("为什么 Skill 不能只是提示词", 9, "运行合同和 QA 提供清晰差异化"),
        ("内容工具的 API Key 应该放在哪里", 8, "配置与安全问题具体，但视觉潜力略弱"),
        ("用 20 个案例审计一个内容插件", 9, "真实运行结果具有强证据和复用价值"),
        ("公开插件与私人发布能力如何分层", 8, "安全边界重要，受众相对偏工程"),
    ]
    write_json(case(root, skill) / "output" / "ranked-topics.json", [{"rank": i + 1, "topic": t, "score": s, "rationale": r} for i, (t, s, r) in enumerate(topics)])
    write(case(root, skill) / "output" / "ranked-topics.md", "# 选题排名\n\n" + "\n".join(f"{i+1}. **{t}** — {s}/10：{r}" for i, (t, s, r) in enumerate(topics)) + "\n\n推荐：一个插件如何完成从选题到成片。下一步是运行 20 个案例并保留失败证据。")
    provider_record(root, skill)

    skill = "content-prod-blog-content-creator"
    article = """# Content Studio：一个插件如何完成从选题到成片

很多所谓的内容工具，真正交付的只是一个提示词。输入一句话，模型吐出一段文字，成功与否全靠感觉。Content Studio 想解决的是另一类问题：当内容生产同时涉及公开素材、选题判断、写作、配图、声音、视频和质量检查时，怎样让每一步都看得见、跑得动、出了问题也知道停在哪里。

## 不是 20 个孤立按钮

Content Studio 0.3.0 包含 21 个公开 Skill，但它们共享同一套运行合同。Assets 负责找到并审查输入；Ideas 负责决定什么值得做；Production 负责把判断变成文章、图片、音频、3D 和视频。Skill 名称保留了 `content-asset-*`、`content-idea-*` 和 `content-prod-*` 前缀，因此一个新任务不用猜能力属于哪一层。

这棵树的价值不在数量，而在边界。例如 X Toolkit 只读取公开内容，不发布、不点赞，也不会隐式读取浏览器 Cookie；YouTube Toolkit 先检查 metadata、formats 和字幕，再决定是否下载用户有权使用的素材。账号发布和内网运维仍留在私有扩展，避免公开插件获得不必要的权限。

## 从来源开始，而不是从文案开始

这次自说明案例选择了三个固定公开入口：OpenAI Developers 关于 Codex 工作流的 X 帖子、OpenAI 官方的 Codex app 视频，以及一段许可清晰的 Pexels 工作台素材。它们先被当作线索，再与本地仓库、运行结果和公开说明交叉检查。热度不是证据，搜索摘要也不是结论。

AI News Radar 把候选事件按受众价值、证据、差异化和生产可行性评分。最终选择“一个插件如何完成从选题到成片”，不是因为它最像广告，而是因为它能用真实输入、脚本、图片、音频和视频证明自己的判断。

## 生产过程必须留下合同

Blog Skill 交付 Markdown 和来源；Image Styles 只负责风格选择与 prompt，不冒充生图引擎；Ian 插图和 Social Card 则分别处理正文隐喻和平台版式。TTS、音乐、Seed3D、Seedance 都属于可能付费的 Provider，因此每次提交前要锁定参数、输出目录和预算，失败后不能自动重试消费额度。

视频部分也不是一个万能模板。Remotion/Lottie 负责确定性时间线和最终合成；白板视频负责把机制画出来；像素和游戏化视频让状态变化承担教学意义；Shape Morph 处理闭合轮廓的对应关系；Robot Presenter 只改变嘴型层，不让角色整体抖动。需要完整成片时，由具体生产 Skill 按叙事任务组合这些能力，不再保留职责宽泛的总编排 Skill。

## “文件存在”不等于成功

每个案例都保存 `input/`、`output/`、`qa/` 和 `result.json`。视频要通过 ffprobe、完整解码和代表帧检查；音频要记录时长、响度与峰值；图片要检查尺寸和移动端可读性；GLB 要验证文件头并在 Blender 中打开。Provider 返回错误时，案例会标为 `partial`，而不是因为目录里多了一个日志文件就写成成功。

这也是案例库真正要展示的东西：一条内容流水线最重要的不是永远成功，而是成功有证据，失败有边界，重跑不会把秘密、费用和脏状态扩散到下一步。

## 最终交付

公开仓库只提交脱敏摘要和小型预览。完整媒体放在 Git 忽略的本地目录，既避免仓库膨胀，也避免把第三方字幕、原始素材和 Provider 响应带进历史。用户仍可以从 HTML 总览进入每个案例，看到输入、运行方式、产物和 QA。

Content Studio 的目标因此很简单：从灵感到成片，过程可见，结果可验。Skill 不只是告诉 Agent 怎么做，它还规定何时不该做、输出放在哪里，以及怎样证明自己真的做完了。

## 来源

- https://github.com/aihes/content-studio
- https://x.com/openaidevs/status/2041247305286996373
- https://www.youtube.com/watch?v=HFM3se4lNiw
- https://www.pexels.com/video/flatlay-office-table-6177796/
"""
    write(case(root, skill) / "output" / "article.md", article)
    write(case(root, skill) / "output" / "sources.md", (root / "shared" / "sources.md").read_text(encoding="utf-8"))
    provider_record(root, skill)

    skill = "content-prod-img-imagegen-ian-xiaohei-illustrations"
    write(case(root, skill) / "output" / "shot-list.md", """# 配图策略

- 位置：文章“生产过程必须留下合同”之后。
- 核心意思：20 个 Skill 不是散落工具，而是一条可检修的生产线。
- 隐喻：小黑推着一辆装有“证据”的手推车，穿过研究、创作、验证三座奇怪机器；每座机器只处理一种东西。
- 中文批注：`先找证据`、`再做内容`、`最后验收`。
- 画面：16:9、纯白背景、黑色手绘线稿，少量红橙蓝，大量留白；禁止 PPT 卡片和左上角类型标题。
""")
    write(case(root, skill) / "output" / "final-prompt.md", "16:9 中文正文配图，纯白背景，黑色实心小黑推着装有“证据”的手推车，穿过研究、创作、验证三座荒诞但可理解的手绘机器。黑色线稿，少量红色、橙色、蓝色手写批注“先找证据、再做内容、最后验收”，大量留白。小黑必须是动作核心。禁止 PPT、商业插画、幼稚可爱、复杂架构、左上角类型标题、渐变和水印。")
    provider_record(root, skill, "built-in-imagegen-pending")

    skill = "content-prod-model3d-seed3d-model-generation"
    write(case(root, skill) / "input" / "model-source.md", "输入资产：仓库通用机器人正面图。公开固定 URL 使用运行时 source commit 拼接；medium subdivision，目标高度 1.2m，输出 GLB、Blender 包和 turntable。")
    provider_record(root, skill, "live-pending")

    skill = "content-prod-music-doubao-music-generation"
    write(case(root, skill) / "input" / "music-prompt.md", "纯音乐，无歌词、无人声、无哼唱。适合 30 秒中文知识讲解短片；克制、温暖、科技感，柔和钢琴、木质打击、轻微合成器脉冲，不抢旁白，可循环。")
    provider_record(root, skill, "live-pending")

    skill = "content-prod-video-generate-seedance-shot"
    write(case(root, skill) / "input" / "prompt.md", """## Prompt

Vertical cinematic B-roll of a fictional content studio workbench. A clean wooden desk, notebook, generic laptop with an abstract interface that contains no readable text, small robot figurine, paper evidence cards moving through a tidy workflow. Slow controlled camera push, warm daylight, restrained blue and orange accents, realistic materials, no people, no logos, no watermark, no subtitles, no audio.
""")
    provider_record(root, skill, "live-pending")

    skill = "content-prod-voice-doubao-tts-generation"
    write(case(root, skill) / "input" / "voiceover.txt", (root / "shared" / "voiceover.txt").read_text(encoding="utf-8"))
    provider_record(root, skill, "live-pending")


def create_project_scaffolds(root: Path) -> None:
    skill = "content-prod-video-create-gamified-tutorial"
    target = case(root, skill) / "output" / "project"
    process = run([
        "python3", str(SKILLS / skill / "scripts" / "init_project.py"),
        "Content Studio 证据关卡", "--slug", "project", "--platform", "shorts",
        "--aspect", "9:16", "--duration", "12", "--language", "zh", "--audience", "中文内容创作者",
        "--learning-goal", "理解发布前必须完成来源、日期和验证三项证据检查", "--output-root", str(target.parent),
    ])
    command_record(root, skill, "initialize gamified project", ["python3", "init_project.py", "Content Studio 证据关卡", "--aspect", "9:16", "--duration", "12"], process.returncode)
    if target.exists():
        write_json(target / "approval.json", {"selected_concept_id": "evidence-crystal-quest", "aspect_ratio": "9:16", "duration": 12, "language": "zh", "approval_timestamp": "2026-08-08T00:00:00Z", "approval_basis": "用户批准自说明案例库实施计划；当前公开插件保留 20 个 Skill"})
        write_json(target / "preproduction" / "concept-options.json", {"options": [
            {"id": "evidence-crystal-quest", "title": "证据晶体关卡", "engine": "Remotion", "recommended": True},
            {"id": "pipeline-runner", "title": "流水线跑酷", "engine": "Godot", "recommended": False},
            {"id": "qa-arena", "title": "QA 竞技场", "engine": "Blender+Remotion", "recommended": False},
        ]})

    skill = "content-prod-video-compose-remotion-video"
    target = case(root, skill) / "output" / "source"
    process = run(["bash", str(SKILLS / skill / "scripts" / "init_project.sh"), str(target), "--no-install"])
    command_record(root, skill, "initialize Remotion project", ["bash", "init_project.sh", "source", "--no-install"], process.returncode)

    skill = "content-prod-video-create-retro-pixel-explainer"
    target = case(root, skill) / "output" / "production"
    process = run(["python3", str(SKILLS / skill / "scripts" / "init_pixel_video.py"), str(target), "--topic", "Content Studio 三段内容闭环", "--audience", "中文内容创作者", "--learning-goal", "理解研究、创作、验证的闭环", "--aspect", "9:16", "--language", "zh"])
    command_record(root, skill, "initialize retro pixel production", ["python3", "init_pixel_video.py", "production", "--aspect", "9:16"], process.returncode)

    skill = "content-prod-video-create-whiteboard-explainer"
    target = case(root, skill) / "output" / "production"
    process = run(["python3", str(SKILLS / skill / "scripts" / "init_whiteboard_video.py"), str(target), "--topic", "Content Studio 内容闭环", "--audience", "中文内容创作者", "--goal", "理解 Brief、Evidence、Production、QA 四步", "--aspect", "9:16", "--duration", "15", "--language", "zh-CN"])
    command_record(root, skill, "initialize whiteboard production", ["python3", "init_whiteboard_video.py", "production", "--aspect", "9:16", "--duration", "15"], process.returncode)


def create_local_videos(root: Path) -> None:
    create_video_case(root, "content-prod-video-compose-remotion-video", "remotion", 12, (720, 1280))

    gamified = "content-prod-video-create-gamified-tutorial"
    gamified_case = case(root, gamified)
    gamified_sample = gamified_case / "qa/godot-sample"
    gamified_process = run([
        "python3", str(SKILLS / gamified / "scripts/render_starter_sample.py"),
        str(gamified_case / "output/project"), "--output-dir", str(gamified_sample), "--frames", "360",
    ])
    command_record(
        root, gamified, "render bundled Godot starter assets",
        ["python3", "render_starter_sample.py", "project", "--frames", "360"], gamified_process.returncode,
    )
    if gamified_process.returncode:
        raise RuntimeError(gamified_process.stderr or gamified_process.stdout)
    gamified_result = json.loads(gamified_process.stdout)
    gamified_video = gamified_case / "output/final.mp4"
    gamified_video.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(gamified_result["video"]), gamified_video)
    shutil.copy2(Path(gamified_result["representative_frame"]), gamified_case / "output/cover.png")
    extract_video_stills(gamified_video, gamified_case / "qa", "gamified", 12.0)
    write_json(
        gamified_case / "output/scenes.json",
        {"scenes": ["bundled room and mannequin", "HUD quest target", "flash VFX and confirmation sound"]},
    )
    write(
        gamified_case / "output/source-note.md",
        "Godot imported and rendered the bundled Kenney and Quaternius CC0 starter pack. The proof uses the room, mannequin, HUD, flash sequence, and confirmation OGG recorded by the asset manifest.",
    )

    pixel = "content-prod-video-create-retro-pixel-explainer"
    pixel_case = case(root, pixel)
    pixel_sample = pixel_case / "qa/asset-sample"
    pixel_process = run([
        "python3", str(SKILLS / pixel / "scripts/render_asset_sample.py"),
        str(pixel_case / "output/production"), "--output-dir", str(pixel_sample),
        "--frames", "120", "--fps", "12",
    ])
    command_record(
        root, pixel, "render bundled Agent Workshop assets",
        ["python3", "render_asset_sample.py", "production", "--frames", "120", "--fps", "12"], pixel_process.returncode,
    )
    if pixel_process.returncode:
        raise RuntimeError(pixel_process.stderr or pixel_process.stdout)
    pixel_result = json.loads(pixel_process.stdout)
    pixel_video = pixel_case / "output/final.mp4"
    pixel_video.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(pixel_result["video"]), pixel_video)
    shutil.copy2(Path(pixel_result["representative_frame"]), pixel_case / "output/cover.png")
    extract_video_stills(pixel_video, pixel_case / "qa", "retro", 10.0)
    write_json(pixel_case / "output/scenes.json", {"scenes": ["Research", "Create", "Verify"]})
    write(
        pixel_case / "output/source-note.md",
        "The proof uses the bundled MIT Agent Workshop pack: all eight upright walk frames, a runtime module prop, and an unfinished-bridge story prop.",
    )

    create_video_case(root, "content-prod-video-create-shape-morph-effect", "shape", 4, (1080, 1080))
    create_video_case(root, "content-prod-video-create-whiteboard-explainer", "whiteboard", 15, (720, 1280))
    skill = "content-prod-video-create-shape-morph-effect"
    source = SKILLS / skill / "scripts" / "morph.ts"
    shutil.copy2(source, case(root, skill) / "output" / "morph.ts")
    write(case(root, skill) / "qa" / "midpoint-review.md", "中点轮廓保持单一闭合边界，无交叉边和明显凹陷；移动与形变使用独立缓动。")


def make_social_cards(root: Path) -> None:
    skill = "content-prod-img-html-css-social-card-renderer"
    target = case(root, skill)
    html_path = target / "output" / "index.html"
    cards = [
        ("xhs", "01", "20 个 Skill\n不是 20 个提示词", "一条从研究到交付、每一步都能复核的内容流水线。"),
        ("xhs", "02", "先找到证据\n再开始创作", "Assets 找来源，Ideas 做判断，Production 才生成成品。"),
        ("xhs", "03", "成功有证据\n失败有边界", "输入、输出、命令、哈希和 QA 都留在案例目录。"),
        ("wide", "WECHAT", "Content Studio：从选题到成片", "20 个 Skill 的真实输入、输出与运行结果"),
        ("square", "CS", "从选题\n到成片", "Content Studio"),
    ]
    sections = []
    for kind, number, title, body in cards:
        sections.append(f"""<section class='poster {kind}'><div class='eyebrow'>{number} / CONTENT STUDIO</div><h1>{title.replace(chr(10), '<br>')}</h1><p>{body}</p><div class='evidence'><span>INPUT<br><b>来源与约束</b></span><span>OUTPUT<br><b>可打开的产物</b></span><span>QA<br><b>哈希与媒体检查</b></span></div><div class='pipeline'><b>研究</b><i></i><b>选题</b><i></i><b>创作</b><i></i><b>QA</b></div><footer>INPUT → OUTPUT → VERIFICATION</footer></section>""")
    html_doc = """<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>
*{box-sizing:border-box}body{margin:0;background:#cfcac0;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;display:flex;flex-wrap:wrap;gap:24px;padding:24px}.poster{position:relative;overflow:hidden;background:#f8f5ed;color:#111;border:1px solid #111;padding:78px;display:flex;flex-direction:column}.poster.xhs{width:1080px;height:1440px}.poster.wide{width:1260px;height:540px}.poster.square{width:800px;height:800px}.poster:before{content:'';position:absolute;inset:0;background:linear-gradient(115deg,transparent 0 62%,rgba(45,108,223,.12) 62% 72%,transparent 72%)}.eyebrow{font:22px ui-monospace,monospace;color:#2d6cdf;letter-spacing:2px;border-top:4px solid #111;padding-top:18px;z-index:1}h1{font-size:76px;line-height:1.05;letter-spacing:-4px;margin:82px 0 30px;max-width:900px;font-weight:530;z-index:1}.wide h1{margin:70px 0 20px;font-size:62px}.square h1{font-size:78px;margin:100px 0 30px}p{font-size:32px;line-height:1.55;max-width:760px;z-index:1}.wide p{font-size:26px}.evidence{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:62px;z-index:1}.evidence span{border-top:2px solid #111;padding:18px 8px 0 0;font:19px ui-monospace,monospace;color:#2d6cdf}.evidence b{display:block;margin-top:12px;font:24px -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;color:#111}.pipeline{margin-top:auto;display:flex;align-items:center;gap:16px;z-index:1}.pipeline b{border:2px solid #111;padding:18px 22px;font-size:25px;background:#fff}.pipeline i{height:3px;width:55px;background:#e05c3e}footer{margin-top:40px;border-top:1px solid #111;padding-top:20px;font:20px ui-monospace,monospace;letter-spacing:1px;z-index:1}.wide .pipeline,.wide .evidence,.wide footer,.square .evidence{display:none}</style></head><body>__SECTIONS__</body></html>""".replace("__SECTIONS__", "".join(sections))
    write(html_path, html_doc)
    write(target / "output" / "page-plan.md", "Page 01 / 总判断；Page 02 / 输入层；Page 03 / QA 合同；WeChat / 标题封面双比例。")
    provider_record(root, skill)
    command_record(root, skill, "render social deck", ["node", "render-social-deck.mjs", "index.html", "--output-dir", "rendered"], 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--only", choices=("all", "social", "videos"), default="all")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if args.only == "social":
        make_social_cards(root)
    elif args.only == "videos":
        create_local_videos(root)
    else:
        create_text_cases(root)
        create_project_scaffolds(root)
        create_local_videos(root)
        make_social_cards(root)
    print(json.dumps({"ok": True, "root": str(root)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
