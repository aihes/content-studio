from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import importlib.util

from deploy.multica.content_studio_worker import Worker, WorkerError, shanghai_day


class MulticaWorkerTest(unittest.TestCase):
    def test_paid_budget_uses_the_asia_shanghai_calendar_day(self) -> None:
        self.assertEqual(shanghai_day(datetime(2026, 8, 8, 13, 30, tzinfo=timezone.utc)), "2026-08-08")
        self.assertEqual(shanghai_day(datetime(2026, 8, 8, 16, 30, tzinfo=timezone.utc)), "2026-08-09")

    def test_server_routing_covers_the_public_21_exactly_once(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        runner_path = repo / "plugins" / "content-studio" / "scripts" / "content_studio.py"
        client_path = repo / "deploy" / "multica" / "skills" / "content-studio-server" / "scripts" / "content_studio_server.py"
        def load(name: str, path: Path):
            spec = importlib.util.spec_from_file_location(name, path)
            assert spec and spec.loader
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
        runner = load("content_studio_runner_modes", runner_path)
        client = load("content_studio_server_modes", client_path)
        skills = {path.name for path in (repo / "plugins" / "content-studio" / "skills").iterdir() if path.is_dir()}
        self.assertEqual(set(runner.SERVER_EXECUTION_MODES), skills)
        self.assertEqual(client.MODES, runner.SERVER_EXECUTION_MODES)
        counts = {mode: list(client.MODES.values()).count(mode) for mode in set(client.MODES.values())}
        self.assertEqual(counts, {"native": 5, "host-connector": 10, "render-handoff": 6})
        commands = runner.setup_commands("server")
        self.assertFalse(any("requirements-media.lock" in part for command in commands for part in command))
        self.assertTrue(any(command[:2] == ["npm", "ci"] for command in commands))
        self.assertFalse(any(command[-2:] == ["install", "chromium"] for command in commands))

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="content-studio-worker-test-")
        root = Path(self.temp.name)
        release = root / "release"
        runner = release / "plugins" / "content-studio" / "bin" / "content-studio"
        runner.parent.mkdir(parents=True)
        runner.write_text("#!/bin/sh\nprintf '{\"ok\":true}\\n'\n", encoding="utf-8")
        runner.chmod(0o755)
        allowed = root / "inputs"
        allowed.mkdir()
        self.env = patch.dict(
            os.environ,
            {
                "CONTENT_STUDIO_WORKER_TOKEN": "worker-token-12345678901234567890",
                "CONTENT_STUDIO_JOB_ROOT": str(root / "jobs"),
                "CONTENT_STUDIO_DB_PATH": str(root / "worker.db"),
                "CONTENT_STUDIO_RELEASE_ROOT": str(release),
                "CONTENT_STUDIO_ALLOWED_INPUT_ROOT": str(allowed),
                "CONTENT_STUDIO_DAILY_LIMIT_CNY": "50",
                "CONTENT_STUDIO_COST_CNY_TTS": "2.5",
            },
            clear=False,
        )
        self.env.start()
        self.worker = Worker()

    def tearDown(self) -> None:
        self.worker.queue.join()
        self.env.stop()
        self.temp.cleanup()

    def wait(self, job_id: str) -> dict:
        for _ in range(100):
            job = self.worker.get_job(job_id)["job"]
            if job["status"] in {"succeeded", "failed"}:
                return job
            time.sleep(0.02)
        self.fail("job did not finish")

    def test_async_job_and_idempotency(self) -> None:
        first = self.worker.submit({"profile": "yangguangyulu", "action": "diagnostic", "request_id": "request-0001", "allow_paid": False, "input": {}})
        second = self.worker.submit({"profile": "yangguangyulu", "action": "diagnostic", "request_id": "request-0001", "allow_paid": False, "input": {}})
        self.assertEqual(first["job"]["id"], second["job"]["id"])
        self.assertEqual(self.wait(first["job"]["id"])["status"], "succeeded")

    def test_paid_confirmation_budget_and_provider_idempotency(self) -> None:
        with self.assertRaisesRegex(WorkerError, "allow_paid"):
            self.worker.submit({"profile": "yangguangyulu", "action": "tts.generate", "request_id": "request-paid-0001", "allow_paid": False, "input": {"text": "测试"}})
        submitted = self.worker.submit({"profile": "yangguangyulu", "action": "tts.generate", "request_id": "request-paid-0001", "allow_paid": True, "input": {"text": "测试"}})
        self.assertEqual(submitted["job"]["cost_upper_cny"], 2.5)
        duplicate = self.worker.submit({"profile": "yangguangyulu", "action": "tts.generate", "request_id": "request-paid-0001", "allow_paid": True, "input": {"text": "另一次", "format": "wav"}})
        self.assertEqual(duplicate["job"]["id"], submitted["job"]["id"])
        self.assertEqual(self.wait(submitted["job"]["id"])["status"], "succeeded")

    def test_absolute_worker_input_is_bounded_to_staging_root(self) -> None:
        outside = Path(self.temp.name) / "outside.html"
        outside.write_text("outside", encoding="utf-8")
        with self.assertRaisesRegex(WorkerError, "outside"):
            self.worker.command_for("social-card.render", {"input_path": str(outside)}, Path(self.temp.name), Path(self.temp.name))

    def test_secret_is_not_stored_in_job_input(self) -> None:
        with self.assertRaisesRegex(WorkerError, "Unsupported input fields"):
            self.worker.submit({"profile": "yangguangyulu", "action": "diagnostic", "request_id": "request-0003", "allow_paid": False, "input": {"api_key": "not-allowed"}})
        database = Path(os.environ["CONTENT_STUDIO_DB_PATH"]).read_bytes()
        self.assertNotIn(b"not-allowed", database)

    def test_raw_provider_responses_are_pruned_before_artifact_listing(self) -> None:
        output = Path(self.temp.name) / "provider-output"
        (output / "logs").mkdir(parents=True)
        (output / "logs" / "latest-response.json").write_text('{"signed_url":"secret"}', encoding="utf-8")
        (output / "video.mp4").write_bytes(b"video")
        self.worker.prune_private_output("seedance.generate", output)
        self.assertFalse((output / "logs").exists())
        self.assertTrue((output / "video.mp4").is_file())

        (output / "request-payload.json").write_text('{"prompt":"private"}', encoding="utf-8")
        (output / "query-final.json").write_text('{"url":"signed"}', encoding="utf-8")
        (output / "bgm.mp3").write_bytes(b"audio")
        self.worker.prune_private_output("music.generate", output)
        self.assertFalse((output / "request-payload.json").exists())
        self.assertFalse((output / "query-final.json").exists())
        self.assertTrue((output / "bgm.mp3").is_file())


if __name__ == "__main__":
    unittest.main()
