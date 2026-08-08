#!/usr/bin/env python3

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("init_whiteboard_video.py")


class InitWhiteboardVideoTest(unittest.TestCase):
    def test_initializes_expected_files_without_overwriting(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            production = Path(temporary) / "production"
            command = [
                sys.executable,
                str(SCRIPT),
                str(production),
                "--topic",
                "共享知识库",
                "--audience",
                "企业团队",
                "--goal",
                "理解价值与选型",
                "--aspect",
                "16:9",
                "--duration",
                "100",
            ]
            subprocess.run(command, check=True, capture_output=True, text=True)
            plan_path = production / "preproduction/whiteboard-plan.json"
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            self.assertEqual((plan["width"], plan["height"]), (1920, 1080))
            self.assertEqual(plan["preproduction_gate"]["required_keyframes"], 3)
            self.assertTrue((production / "src/components/WhiteboardPrimitives.tsx").exists())
            self.assertTrue((production / "public/whiteboard-assets/hand-marker.png").exists())
            marker_manifest = json.loads(
                (production / "public/whiteboard-assets/hand-marker.json").read_text(encoding="utf-8")
            )
            self.assertEqual(marker_manifest["tip"], {"x": 114, "y": 1098})
            self.assertTrue(marker_manifest["mirror"]["supported"])
            self.assertEqual(
                hashlib.sha256(
                    (production / "public/whiteboard-assets/hand-marker.png").read_bytes()
                ).hexdigest(),
                "be7cdca6510676328f47c0ead488e5b8f8647fe1fed8d5112e102d667e51ff1f",
            )
            self.assertFalse((production / "public/whiteboard-assets/hand-marker.svg").exists())
            self.assertFalse(
                (production / "public/whiteboard-assets/default-hand-marker.png").exists()
            )
            self.assertTrue((production / "public/whiteboard-assets/example-scene.svg").exists())
            self.assertTrue((production / "subtitles").is_dir())
            video_source = (production / "src/WhiteboardExplainer.tsx").read_text(encoding="utf-8")
            primitives_source = (
                production / "src/components/WhiteboardPrimitives.tsx"
            ).read_text(encoding="utf-8")
            self.assertNotIn("hand-marker.svg", video_source)
            self.assertIn("tipX: 114", primitives_source)
            self.assertIn("tipY: 1098", primitives_source)
            self.assertIn("sourceWidth - sourceTipX", primitives_source)
            self.assertIn("scaleX(-1)", primitives_source)
            metadata = json.loads((production / "production.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["format"], {"width": 1920, "height": 1080, "fps": 30})
            self.assertEqual(metadata["commands"]["install"], "npm ci")
            self.assertEqual(metadata["commands"]["render"], "npm run render")
            package = json.loads((production / "package.json").read_text(encoding="utf-8"))
            self.assertEqual(package["name"], "content-studio-whiteboard-production")
            self.assertEqual(package["scripts"]["typecheck"], "tsc -p tsconfig.json")
            self.assertEqual(package["dependencies"]["remotion"], "4.0.487")
            lock_text = (production / "package-lock.json").read_text(encoding="utf-8")
            lock = json.loads(lock_text)
            self.assertEqual(lock["name"], "content-studio-whiteboard-production")
            self.assertEqual(lock["packages"][""]["dependencies"], package["dependencies"])
            self.assertNotIn("bnpm.byted", lock_text)
            self.assertNotIn("bytedance", lock_text)
            self.assertTrue((production / "src/Root.tsx").exists())
            self.assertIn(
                "durationInFrames={3000}",
                (production / "src/Root.tsx").read_text(encoding="utf-8"),
            )

            voiceover = production / "voiceover.txt"
            voiceover.write_text("do not replace\n", encoding="utf-8")
            subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertEqual(voiceover.read_text(encoding="utf-8"), "do not replace\n")


if __name__ == "__main__":
    unittest.main()
