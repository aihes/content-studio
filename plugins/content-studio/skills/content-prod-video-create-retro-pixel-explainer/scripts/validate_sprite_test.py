#!/usr/bin/env python3

from __future__ import annotations

import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw


MODULE_PATH = Path(__file__).with_name("validate_sprite.py")
SPEC = importlib.util.spec_from_file_location("validate_sprite", MODULE_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


class ValidateSpriteTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.library = Path(self.temp.name)
        (self.library / "frames").mkdir()
        (self.library / "aseprite").mkdir()
        self.asset = {
            "id": "fixture",
            "animation": {
                "frames_glob": "frames/frame-*.png",
                "frame_count": 2,
                "fps": 2,
                "canvas": [20, 20],
                "pivot": [10, 18],
                "baseline_y": 18,
                "tag": "test",
                "aseprite_json": "aseprite/test.json",
                "thresholds": {
                    "max_center_drift": 0,
                    "max_height_range": 0,
                    "max_baseline_drift": 0,
                    "max_baseline_offset": 0,
                },
            },
        }
        for index in range(2):
            self._write_frame(index, (7, 6, 13, 18))
        self.metadata = {
            "frames": [{"duration": 500}, {"duration": 500}],
            "meta": {
                "size": {"w": 40, "h": 20},
                "frameTags": [{"name": "test", "from": 0, "to": 1}],
                "slices": [{"name": "robot-anchor", "keys": [{"pivot": {"x": 10, "y": 18}}]}],
            },
        }
        self._write_metadata()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write_frame(self, index: int, bbox: tuple[int, int, int, int], size=(20, 20)) -> None:
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        left, top, right, bottom = bbox
        ImageDraw.Draw(image).rectangle((left, top, right - 1, bottom - 1), fill=(120, 140, 150, 255))
        image.save(self.library / "frames" / f"frame-{index}.png")

    def _write_metadata(self) -> None:
        (self.library / "aseprite" / "test.json").write_text(json.dumps(self.metadata), encoding="utf-8")

    def test_valid_fixture(self) -> None:
        self.assertEqual([], VALIDATOR.validate(self.asset, self.library))

    def test_rejects_missing_pivot(self) -> None:
        self.metadata["meta"]["slices"] = []
        self._write_metadata()
        self.assertTrue(any("pivot" in error for error in VALIDATOR.validate(self.asset, self.library)))

    def test_rejects_mismatched_canvas(self) -> None:
        self._write_frame(1, (7, 6, 13, 18), size=(22, 20))
        self.assertTrue(any("size" in error for error in VALIDATOR.validate(self.asset, self.library)))

    def test_rejects_height_or_baseline_jump(self) -> None:
        self._write_frame(1, (7, 2, 13, 16))
        errors = VALIDATOR.validate(self.asset, self.library)
        self.assertTrue(any("height" in error or "baseline" in error for error in errors))

    def test_template_does_not_flip_by_frame(self) -> None:
        template = Path(__file__).resolve().parents[1] / "assets" / "remotion" / "PixelSprite.tsx"
        source = template.read_text(encoding="utf-8")
        self.assertIn('facing === "left" ? "scaleX(-1)"', source)
        self.assertNotIn("frameIndex % 2", source)
        self.assertNotIn("frameIndex % 2 ===", source)


if __name__ == "__main__":
    unittest.main()
