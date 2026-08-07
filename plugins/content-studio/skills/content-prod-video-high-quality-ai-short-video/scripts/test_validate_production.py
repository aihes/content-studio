#!/usr/bin/env python3

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
INIT = SCRIPT_DIR / "init_ai_short_video.py"
VALIDATE = SCRIPT_DIR / "validate_production.py"


def write_png(path: Path, width: int, height: int) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + (b"\xff\xff\xff" * width) for _ in range(height))
    payload = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def build_complete_fixture(root: Path, *, publish_requested: bool = False) -> None:
    result = subprocess.run(
        [sys.executable, str(INIT), str(root), "--duration", "60"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(result.stderr)

    manifest_path = root / "production.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["qualityGates"]["topicScorecard"] = {
        "audienceValue": 4,
        "conflictStrength": 4,
        "evidenceQuality": 4,
        "visualPotential": 4,
        "timeliness": 4,
        "total": 20,
    }
    manifest["qualityGates"]["preproductionApproved"] = True
    manifest["qualityGates"]["technicalVerified"] = True
    manifest["workflow"]["publishRequested"] = publish_requested
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    (root / "topic-brief.md").write_text(
        "# 选题简报\n\n"
        "主题：AI Agent 为什么死在权限\n\n"
        "核心结论：Agent 的失败往往来自权限边界与执行路径不一致，而不是模型不会推理。\n\n"
        "目标受众：正在构建和部署 AI Agent 的中文工程师。\n\n"
        "一手证据：使用公开文档与可复现实验展示权限错误、修复动作和修复后的输出。\n\n"
        "进入制作：通过，五项总分 20/25，证据质量 4/5。\n",
        encoding="utf-8",
    )
    (root / "evidence-map.md").write_text(
        "# 证据映射\n\n| ID | 主张 | 类型 | 来源 | 状态 |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| C01 | 可验证主张 | fact | https://example.com/primary | verified |\n",
        encoding="utf-8",
    )
    (root / "voiceover.txt").write_text(
        "这是一个完整口播。前三秒展示冲突，随后展示真实证据，并解释机制、方法和结论。" * 5,
        encoding="utf-8",
    )
    (root / "shot-plan.md").write_text(
        "# 镜头计划\n\n"
        "00:00–00:03 展示权限错误和失败结果，建立冲突。\n\n"
        "00:03–00:08 展示真实日志和文档来源，确认不是模型推测。\n\n"
        "00:08–00:30 使用白板解释身份、权限和执行路径的关系。\n\n"
        "00:30–00:50 回到真实界面演示修复动作与输出变化。\n\n"
        "00:50–01:00 用可截图检查表总结，并提示下一条实测内容。\n",
        encoding="utf-8",
    )

    for name in ("hook.png", "evidence.png", "closing.png"):
        write_png(root / "preproduction/keyframes" / name, 9, 16)
    for index in range(8):
        write_png(root / "qa/encoded-frames" / f"frame-{index + 1:02d}.png", 9, 16)

    (root / "out/final.mp4").write_bytes(b"structural-test-video")
    write_png(root / "out/cover-vertical.png", 90, 160)
    write_png(root / "out/cover-4x3.png", 160, 120)
    (root / "subtitles/final/final.srt").write_text(
        "1\n00:00:00,000 --> 00:00:02,000\n开始\n",
        encoding="utf-8",
    )
    (root / "qa/verification.md").write_text(
        "# 校验\n\nffprobe 已检查；ffmpeg 完整解码通过。\n",
        encoding="utf-8",
    )
    (root / "review/gemini-first-pass.json").write_text(
        json.dumps(
            {
                "model": "gemini-2.5-pro-priority",
                "verdict": "修改后发布",
                "blockingIssues": ["已修复的问题"],
                "reviewedAt": "2026-07-24T12:00:00+08:00",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (root / "review/gemini-final.json").write_text(
        json.dumps(
            {
                "model": "gemini-2.5-pro-priority",
                "verdict": "通过",
                "scores": {
                    "hook": 8,
                    "credibility": 9,
                    "informationDensity": 8,
                    "mobileReadability": 9,
                    "visualFinish": 8,
                },
                "blockingIssues": [],
                "reviewedAt": "2026-07-24T13:00:00+08:00",
                "sourceReview": "review/gemini-final-raw.json",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (root / "publish/publish-package.md").write_text(
        "# 发布包\n\n"
        "标题：AI Agent 为什么死在权限？模型之外还有三层边界\n\n"
        "备选标题：Agent 一直报错，问题可能不在模型\n\n"
        "简介：用真实权限错误、官方文档和修复后的输出，解释身份、权限与执行路径为什么必须一致。\n\n"
        "标签：AI Agent、权限、安全、工程实践、人工智能\n\n"
        "声明：示例环境与版本均在视频和证据表中标注。\n",
        encoding="utf-8",
    )


class ValidateProductionTest(unittest.TestCase):
    def validate(self, root: Path, stage: str = "delivery", *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(VALIDATE),
                str(root),
                "--stage",
                stage,
                "--skip-media-check",
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_complete_delivery_passes_structural_audit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "production"
            build_complete_fixture(root)
            result = self.validate(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS: delivery gate", result.stdout)

    def test_required_missing_artifacts_block_delivery(self) -> None:
        cases = {
            "evidence-map.md": "evidence_map",
            "subtitles/final/final.srt": "final_subtitles",
            "out/cover-vertical.png": "coverVertical",
            "out/cover-4x3.png": "cover4x3",
            "qa/verification.md": "technical_verification",
            "review/gemini-final.json": "gemini_final_gate",
        }
        for relative, check_name in cases.items():
            with self.subTest(relative=relative), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "production"
                build_complete_fixture(root)
                path = root / relative
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
                result = self.validate(root)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"[BLOCK] {check_name}", result.stdout)

    def test_topic_threshold_and_evidence_floor_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "production"
            build_complete_fixture(root)
            manifest_path = root / "production.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["qualityGates"]["topicScorecard"].update(
                {"evidenceQuality": 3, "timeliness": 5, "total": 20}
            )
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = self.validate(root, "research")
            self.assertEqual(result.returncode, 1)
            self.assertIn("[BLOCK] topic_scorecard", result.stdout)

    def test_unresolved_templates_block_research(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "production"
            result = subprocess.run(
                [sys.executable, str(INIT), str(root), "--duration", "60"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest_path = root / "production.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["qualityGates"]["topicScorecard"] = {
                "audienceValue": 4,
                "conflictStrength": 4,
                "evidenceQuality": 4,
                "visualPotential": 4,
                "timeliness": 4,
                "total": 20,
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            blocked = self.validate(root, "research")
            self.assertEqual(blocked.returncode, 1)
            self.assertIn("[BLOCK] topic_brief", blocked.stdout)
            self.assertIn("[BLOCK] evidence_map", blocked.stdout)

    def test_publish_requires_explicit_intent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "production"
            build_complete_fixture(root, publish_requested=False)
            blocked = self.validate(root, "publish")
            self.assertEqual(blocked.returncode, 1)
            self.assertIn("[BLOCK] explicit_publish_intent", blocked.stdout)

            manifest_path = root / "production.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["workflow"]["publishRequested"] = True
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            passed = self.validate(root, "publish")
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)

    def test_final_scores_and_blockers_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "production"
            build_complete_fixture(root)
            review_path = root / "review/gemini-final.json"
            review = json.loads(review_path.read_text(encoding="utf-8"))
            review["scores"]["hook"] = 7
            review["blockingIssues"] = ["00:02 证据不可读"]
            review_path.write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
            result = self.validate(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("[BLOCK] gemini_final_gate", result.stdout)


if __name__ == "__main__":
    unittest.main()
