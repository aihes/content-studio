#!/usr/bin/env python3

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("init_ai_short_video.py")


class InitProductionTest(unittest.TestCase):
    def run_init(self, output: Path, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(output),
                "--topic",
                "AI Agent 为什么死在权限",
                "--audience",
                "AI 工程师",
                "--platform",
                "bilibili",
                "--duration",
                "60",
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_initializes_contract_without_private_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "production"
            result = self.run_init(output)
            self.assertEqual(result.returncode, 0, result.stderr)

            required = (
                "topic-brief.md",
                "evidence-map.md",
                "voiceover.txt",
                "shot-plan.md",
                "production.json",
                "qa/verification.md",
                "review/gemini-final.json",
                "publish/publish-package.md",
            )
            for relative in required:
                self.assertTrue((output / relative).is_file(), relative)

            manifest = json.loads((output / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["topic"]["title"], "AI Agent 为什么死在权限")
            self.assertEqual(manifest["format"]["durationSeconds"], 60)
            self.assertFalse(manifest["workflow"]["publishRequested"])

            combined = "\n".join(
                path.read_text(encoding="utf-8", errors="replace")
                for path in output.rglob("*")
                if path.is_file()
            ).lower()
            for forbidden in (
                "voiceid",
                "api_key",
                "modelhub_ak",
                ".modelhub.keys",
                "s_yp",
            ):
                self.assertNotIn(forbidden, combined)

    def test_refuses_nonempty_directory_and_preserves_with_allow_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "production"
            self.assertEqual(self.run_init(output).returncode, 0)
            brief = output / "topic-brief.md"
            brief.write_text("KEEP ME\n", encoding="utf-8")

            refused = self.run_init(output)
            self.assertEqual(refused.returncode, 2)
            allowed = self.run_init(output, "--allow-existing")
            self.assertEqual(allowed.returncode, 0, allowed.stderr)
            self.assertEqual(brief.read_text(encoding="utf-8"), "KEEP ME\n")

    def test_rejects_duration_outside_short_video_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "production"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(output), "--duration", "30"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("between 45 and 90", result.stderr)


if __name__ == "__main__":
    unittest.main()
