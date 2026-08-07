#!/usr/bin/env python3

from __future__ import annotations

import re
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parent.parent / "SKILL.md"


class SkillContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SKILL.read_text(encoding="utf-8")
        frontmatter = cls.text.split("---", 2)[1]
        match = re.search(r"^description:\s*(.+)$", frontmatter, flags=re.MULTILINE)
        if not match:
            raise AssertionError("description missing")
        cls.description = match.group(1)

    def test_positive_trigger_families_are_declared(self) -> None:
        for phrase in (
            "基于最近 AI 热门视频做内容",
            "找选题并制作",
            "按照这种白板加真实证据的风格复刻",
            "制作并审片",
            "发布包",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.description)

    def test_simple_edit_and_isolated_asset_are_out_of_scope(self) -> None:
        self.assertIn("rather than a simple edit or isolated asset", self.description)

    def test_required_skill_routes_are_present(self) -> None:
        for dependency in (
            "topic-discovery",
            "whiteboard-explainer-video",
            "aidp-video-recognition",
            "doubao-tts-generation",
        ):
            with self.subTest(dependency=dependency):
                self.assertIn(dependency, self.text)


if __name__ == "__main__":
    unittest.main()
