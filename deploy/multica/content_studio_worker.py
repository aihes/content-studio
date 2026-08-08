#!/usr/bin/env python3
"""Single-concurrency Content Studio host worker with bounded async jobs."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue
from urllib.parse import unquote, urlparse
from zoneinfo import ZoneInfo

VERSION = "0.3.1"
MAX_REQUEST_BYTES = 64 * 1024
MAX_FILE_BYTES = 250 * 1024 * 1024
MAX_JOB_BYTES = 500 * 1024 * 1024
MIN_FREE_BYTES = 1024 * 1024 * 1024
RETENTION_SECONDS = 24 * 60 * 60
REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{7,127}$")
PROFILE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
JOB_ID_RE = re.compile(r"^[0-9a-f-]{36}$")
SAFE_TEXT_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
SECRET_RE = re.compile(
    r"(?i)((?:api[_-]?key|token|secret|authorization|cookie|password)\s*[:=]\s*)[^\s,}\]]+"
)
SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")


class WorkerError(RuntimeError):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


def redact(value: str, limit: int = 1200) -> str:
    return SECRET_RE.sub(r"\1[REDACTED]", value)[:limit]


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def shanghai_day(at: datetime | None = None) -> str:
    current = at or datetime.now(tz=SHANGHAI_TZ)
    if current.tzinfo is None:
        raise ValueError("shanghai_day requires a timezone-aware datetime")
    return current.astimezone(SHANGHAI_TZ).date().isoformat()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Worker:
    PAID = {
        "seed3d.generate": ("seed3d", "CONTENT_STUDIO_COST_CNY_SEED3D"),
        "music.generate": ("music", "CONTENT_STUDIO_COST_CNY_MUSIC"),
        "seedance.generate": ("seedance", "CONTENT_STUDIO_COST_CNY_SEEDANCE"),
        "tts.generate": ("tts", "CONTENT_STUDIO_COST_CNY_TTS"),
    }
    ALLOWED_FIELDS = {
        "diagnostic": set(),
        "licensed-media.search": {"query", "types", "providers", "orientation", "limit"},
        "social-card.render": {"input_path"},
        "highlight.probe": {"input_path"},
        "highlight.cut": {"input_path", "plan_path"},
        "seed3d.generate": {"input_url", "name", "subdivision", "height"},
        "music.generate": {"text", "duration"},
        "seedance.generate": {"prompt", "duration", "ratio", "resolution"},
        "tts.generate": {"text", "format", "mastering_preset"},
    }
    PRIVATE_OUTPUTS = {
        "music.generate": ("request-payload.json", "create-response.json", "query-final.json", "query-*.json"),
        "seedance.generate": ("logs",),
        "seed3d.generate": ("logs",),
    }

    def __init__(self) -> None:
        self.job_root = Path(os.environ.get("CONTENT_STUDIO_JOB_ROOT", "/var/lib/content-studio/jobs")).resolve()
        self.db_path = Path(os.environ.get("CONTENT_STUDIO_DB_PATH", "/var/lib/content-studio/content-studio.db")).resolve()
        self.release_root = Path(os.environ.get("CONTENT_STUDIO_RELEASE_ROOT", Path(__file__).resolve().parents[2])).resolve()
        self.plugin_root = self.release_root / "plugins" / "content-studio"
        self.runner = self.plugin_root / "bin" / "content-studio"
        self.allowed_input_root = Path(
            os.environ.get("CONTENT_STUDIO_ALLOWED_INPUT_ROOT", "/var/lib/content-studio/inputs")
        ).resolve()
        self.daily_limit = float(os.environ.get("CONTENT_STUDIO_DAILY_LIMIT_CNY", "50"))
        self.token = os.environ.get("CONTENT_STUDIO_WORKER_TOKEN", "")
        if len(self.token) < 24:
            raise WorkerError("worker-token-missing", "CONTENT_STUDIO_WORKER_TOKEN is required", 500)
        if not self.runner.is_file():
            raise WorkerError("release-invalid", "Content Studio runner is missing", 500)
        self.job_root.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.queue: Queue[str] = Queue()
        self._init_db()
        threading.Thread(target=self._work_loop, daemon=True, name="content-studio-worker").start()

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path, timeout=15)
        db.row_factory = sqlite3.Row
        return db

    def _init_db(self) -> None:
        with self.connect() as db:
            db.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS jobs (
                  id TEXT PRIMARY KEY, profile TEXT NOT NULL, request_id TEXT NOT NULL, action TEXT NOT NULL,
                  provider TEXT, status TEXT NOT NULL, input_json TEXT NOT NULL,
                  allow_paid INTEGER NOT NULL, cost_upper_cny REAL NOT NULL DEFAULT 0,
                  error_code TEXT, error_summary TEXT, exit_code INTEGER,
                  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                  UNIQUE(profile, request_id, action)
                );
                CREATE UNIQUE INDEX IF NOT EXISTS one_paid_provider_request
                  ON jobs(profile, request_id, provider) WHERE provider IS NOT NULL;
                CREATE TABLE IF NOT EXISTS budget_ledger (
                  job_id TEXT PRIMARY KEY, day TEXT NOT NULL, provider TEXT NOT NULL,
                  upper_cny REAL NOT NULL, created_at TEXT NOT NULL
                );
                """
            )
            columns = {row["name"] for row in db.execute("PRAGMA table_info(jobs)").fetchall()}
            if "profile" not in columns:
                db.execute("ALTER TABLE jobs ADD COLUMN profile TEXT NOT NULL DEFAULT 'legacy'")
            db.execute("UPDATE jobs SET status='failed', error_code='worker-restarted', error_summary='Worker restarted before completion', updated_at=? WHERE status='running'", (now_iso(),))
            pending = db.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY created_at").fetchall()
        for row in pending:
            self.queue.put(row["id"])

    def authenticate(self, authorization: str) -> None:
        expected = f"Bearer {self.token}"
        if not hmac.compare_digest(hashlib.sha256(authorization.encode()).digest(), hashlib.sha256(expected.encode()).digest()):
            raise WorkerError("unauthorized", "Worker capability is invalid", 401)

    def submit(self, body: dict) -> dict:
        self.cleanup()
        if shutil.disk_usage(self.job_root).free < MIN_FREE_BYTES:
            raise WorkerError("disk-low", "Less than 1 GB free; new jobs are disabled", 507)
        action = str(body.get("action", "")).strip()
        profile = str(body.get("profile", "")).strip()
        request_id = str(body.get("request_id", "")).strip()
        allow_paid = body.get("allow_paid") is True
        inputs = body.get("input", {})
        if action not in self.ALLOWED_FIELDS:
            raise WorkerError("action-invalid", "Action is not allowed")
        if not PROFILE_RE.fullmatch(profile):
            raise WorkerError("profile-invalid", "A valid connector profile is required")
        if not REQUEST_ID_RE.fullmatch(request_id):
            raise WorkerError("request-id-invalid", "request_id must be 8-128 safe characters")
        if not isinstance(inputs, dict):
            raise WorkerError("input-invalid", "input must be an object")
        extra = sorted(set(inputs) - self.ALLOWED_FIELDS[action])
        if extra:
            raise WorkerError("input-invalid", f"Unsupported input fields: {', '.join(extra)}")
        encoded = json.dumps(inputs, ensure_ascii=False, separators=(",", ":"))
        if len(encoded.encode()) > MAX_REQUEST_BYTES or SAFE_TEXT_RE.search(encoded):
            raise WorkerError("input-invalid", "input is too large or contains control characters")

        provider = None
        cost = 0.0
        if action in self.PAID:
            provider, cost_key = self.PAID[action]
            if not allow_paid:
                raise WorkerError("paid-confirmation-required", "allow_paid=true is required for this action", 409)
            try:
                cost = float(os.environ.get(cost_key, ""))
            except ValueError as exc:
                raise WorkerError("cost-unconfigured", f"{provider} cost ceiling is invalid", 503) from exc
            if cost <= 0:
                raise WorkerError("cost-unconfigured", f"{provider} is disabled until a cost ceiling is configured", 503)

        created = now_iso()
        job_id = str(uuid.uuid4())
        with self.connect() as db:
            existing = db.execute("SELECT * FROM jobs WHERE profile=? AND request_id=? AND action=?", (profile, request_id, action)).fetchone()
            if existing:
                return self.public_job(existing)
            if provider:
                total = db.execute("SELECT COALESCE(SUM(upper_cny),0) total FROM budget_ledger WHERE day=?", (shanghai_day(),)).fetchone()["total"]
                if float(total) + cost > self.daily_limit:
                    raise WorkerError("daily-budget-exceeded", "Daily paid-call ceiling would be exceeded", 409)
            try:
                db.execute(
                    "INSERT INTO jobs(id,profile,request_id,action,provider,status,input_json,allow_paid,cost_upper_cny,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (job_id, profile, request_id, action, provider, "queued", encoded, int(allow_paid), cost, created, created),
                )
                if provider:
                    db.execute(
                        "INSERT INTO budget_ledger(job_id,day,provider,upper_cny,created_at) VALUES(?,?,?,?,?)",
                        (job_id, shanghai_day(), provider, cost, created),
                    )
            except sqlite3.IntegrityError as exc:
                raise WorkerError("paid-provider-already-submitted", "This provider already has a job for request_id", 409) from exc
        (self.job_root / job_id / "output").mkdir(parents=True)
        self.queue.put(job_id)
        return self.get_job(job_id)

    def _work_loop(self) -> None:
        while True:
            job_id = self.queue.get()
            try:
                self._run_job(job_id)
            finally:
                self.queue.task_done()

    def _run_job(self, job_id: str) -> None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not row or row["status"] != "queued":
                return
            db.execute("UPDATE jobs SET status='running',updated_at=? WHERE id=?", (now_iso(), job_id))
        action = row["action"]
        inputs = json.loads(row["input_json"])
        job_dir = self.job_root / job_id
        output = job_dir / "output"
        try:
            command = self.command_for(action, inputs, job_dir, output)
            env = os.environ.copy()
            env.setdefault("CONTENT_STUDIO_CONFIG_HOME", "/etc/content-studio")
            env.setdefault("CONTENT_STUDIO_RUNTIME_HOME", f"/opt/content-studio/runtime/{VERSION}")
            proc = subprocess.run(command, cwd=self.release_root, env=env, capture_output=True, text=True, timeout=1800, check=False)
            self.prune_private_output(action, output)
            if proc.returncode:
                raise WorkerError("action-failed", redact(proc.stderr or proc.stdout or "Action failed"), 500)
            self.artifacts(job_id)
            with self.connect() as db:
                db.execute("UPDATE jobs SET status='succeeded',exit_code=0,updated_at=? WHERE id=?", (now_iso(), job_id))
            print(json.dumps({"job_id": job_id, "action": action, "status": "succeeded", "duration_logged": True}), flush=True)
        except (WorkerError, OSError, subprocess.TimeoutExpired) as exc:
            code = exc.code if isinstance(exc, WorkerError) else "action-failed"
            summary = redact(str(exc))
            with self.connect() as db:
                db.execute("UPDATE jobs SET status='failed',error_code=?,error_summary=?,exit_code=1,updated_at=? WHERE id=?", (code, summary, now_iso(), job_id))
            print(json.dumps({"job_id": job_id, "action": action, "status": "failed", "error_code": code}), flush=True)

    def command_for(self, action: str, data: dict, job_dir: Path, output: Path) -> list[str]:
        def run(skill: str, script: str, *args: str) -> list[str]:
            return [str(self.runner), "run", "--output-dir", str(output), skill, script, "--", *args]

        if action == "diagnostic":
            return [str(self.runner), "doctor", "--json", "--target", "multica-server"]
        if action == "licensed-media.search":
            args = ["--query", self.text(data, "query", 240), "--output", str(output / "results.json")]
            for name in ("types", "providers", "orientation", "limit"):
                if name in data:
                    args.extend([f"--{name}", str(data[name])])
            return run("content-asset-licensed-media-finder", "search-assets.mjs", *args)
        if action == "social-card.render":
            source = self.safe_input(data.get("input_path"), {".html"})
            return run("content-prod-img-html-css-social-card-renderer", "render-social-deck.mjs", str(source), "--output-dir", str(output))
        if action == "highlight.probe":
            source = self.safe_input(data.get("input_path"), {".mp4", ".mov", ".mkv", ".webm"})
            return run("content-asset-video-video-highlight-skill", "video_highlight.py", "probe", str(source), "--output", str(output / "probe.json"))
        if action == "highlight.cut":
            source = self.safe_input(data.get("input_path"), {".mp4", ".mov", ".mkv", ".webm"})
            plan = self.safe_input(data.get("plan_path"), {".json"})
            return run("content-asset-video-video-highlight-skill", "video_highlight.py", "cut", str(source), "--plan", str(plan), "--output-dir", str(output))
        if action == "seed3d.generate":
            url = self.https_url(data.get("input_url"))
            args = [url, "--output-dir", str(output)]
            for name in ("name", "subdivision", "height"):
                if name in data:
                    args.extend([f"--{name}", str(data[name])])
            return run("content-prod-model3d-seed3d-model-generation", "seed3d_generate.py", *args)
        if action == "music.generate":
            prompt = self.text(data, "text", 1200)
            duration = max(5, min(60, int(data.get("duration", 30))))
            return run("content-prod-music-doubao-music-generation", "volcengine-ai-music.py", "--out-dir", str(output), "create-bgm", "--text", prompt, "--duration", str(duration), "--poll", "--download")
        if action == "seedance.generate":
            (job_dir / "prompt.txt").write_text(self.text(data, "prompt", 4000), encoding="utf-8")
            args = ["--prompt-file", str(job_dir / "prompt.txt"), "--output-dir", str(output), "--poll"]
            for name in ("duration", "ratio", "resolution"):
                if name in data:
                    args.extend([f"--{name.replace('_', '-')}", str(data[name])])
            return run("content-prod-video-generate-seedance-shot", "seedance-task.py", *args)
        if action == "tts.generate":
            (job_dir / "text.txt").write_text(self.text(data, "text", 4000), encoding="utf-8")
            fmt = str(data.get("format", "mp3"))
            if fmt not in {"mp3", "wav", "ogg_opus"}:
                raise WorkerError("input-invalid", "Unsupported TTS format")
            preset = str(data.get("mastering_preset", "none"))
            if preset not in {"none", "enhanced"}:
                raise WorkerError("input-invalid", "Unsupported mastering preset")
            return run("content-prod-voice-doubao-tts-generation", "synthesize-volcengine-tts.py", "--text-file", str(job_dir / "text.txt"), "--output", str(output / f"speech.{fmt.split('_')[0]}"), "--format", fmt, "--mastering-preset", preset)
        raise WorkerError("action-invalid", "Action is not implemented")

    @staticmethod
    def text(data: dict, key: str, limit: int) -> str:
        value = str(data.get(key, "")).strip()
        if not value or len(value) > limit or SAFE_TEXT_RE.search(value):
            raise WorkerError("input-invalid", f"{key} is missing or too long")
        return value

    @staticmethod
    def https_url(value: object) -> str:
        parsed = urlparse(str(value or ""))
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
            raise WorkerError("input-invalid", "A public HTTPS URL is required")
        return parsed.geturl()

    def safe_input(self, value: object, suffixes: set[str]) -> Path:
        raw = str(value or "")
        candidate = Path(raw)
        if not candidate.is_absolute():
            raise WorkerError("path-invalid", "Worker input must be an internally resolved absolute path")
        if candidate.is_symlink() or not candidate.is_file():
            raise WorkerError("path-invalid", "Input is missing or is a symbolic link")
        resolved = candidate.resolve(strict=True)
        if self.allowed_input_root not in resolved.parents or resolved.suffix.lower() not in suffixes:
            raise WorkerError("path-invalid", "Input is outside the fixed knowledge staging directory")
        if resolved.stat().st_size > MAX_FILE_BYTES:
            raise WorkerError("file-too-large", "Input exceeds 250 MB", 413)
        return resolved

    def artifacts(self, job_id: str) -> list[dict]:
        output = self.job_root / job_id / "output"
        total = 0
        files = []
        for path in sorted(output.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            size = path.stat().st_size
            if size > MAX_FILE_BYTES:
                raise WorkerError("file-too-large", "An artifact exceeds 250 MB", 500)
            total += size
            if total > MAX_JOB_BYTES:
                raise WorkerError("job-too-large", "Artifacts exceed 500 MB", 500)
            relative = path.relative_to(output).as_posix()
            files.append({"id": hashlib.sha256(relative.encode()).hexdigest()[:24], "path": relative, "size": size, "sha256": sha256(path)})
        return files

    def prune_private_output(self, action: str, output: Path) -> None:
        for pattern in self.PRIVATE_OUTPUTS.get(action, ()):
            for candidate in output.glob(pattern):
                resolved = candidate.resolve()
                if output.resolve() not in resolved.parents:
                    raise WorkerError("action-failed", "Private Provider output escaped the job directory", 500)
                if candidate.is_dir() and not candidate.is_symlink():
                    shutil.rmtree(candidate)
                else:
                    candidate.unlink(missing_ok=True)

    def public_job(self, row: sqlite3.Row) -> dict:
        files = self.artifacts(row["id"]) if row["status"] == "succeeded" else []
        return {
            "ok": True,
            "job": {
                "id": row["id"], "profile": row["profile"], "request_id": row["request_id"], "action": row["action"],
                "status": row["status"], "provider": row["provider"],
                "cost_upper_cny": row["cost_upper_cny"], "created_at": row["created_at"],
                "updated_at": row["updated_at"], "error_code": row["error_code"],
                "error_summary": row["error_summary"], "files": files,
            },
        }

    def get_job(self, job_id: str) -> dict:
        if not JOB_ID_RE.fullmatch(job_id):
            raise WorkerError("job-not-found", "Job was not found", 404)
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            raise WorkerError("job-not-found", "Job was not found", 404)
        return self.public_job(row)

    def file_path(self, job_id: str, file_id: str) -> tuple[Path, dict]:
        job = self.get_job(job_id)["job"]
        item = next((entry for entry in job["files"] if entry["id"] == file_id), None)
        if not item:
            raise WorkerError("file-not-found", "Artifact was not found", 404)
        output = (self.job_root / job_id / "output").resolve()
        path = (output / item["path"]).resolve(strict=True)
        if output not in path.parents or path.is_symlink():
            raise WorkerError("file-not-found", "Artifact was not found", 404)
        return path, item

    def cleanup(self) -> None:
        cutoff = time.time() - RETENTION_SECONDS
        with self.connect() as db:
            rows = db.execute("SELECT id FROM jobs WHERE updated_at < ? AND status IN ('succeeded','failed')", (datetime.fromtimestamp(cutoff).astimezone().isoformat(timespec="seconds"),)).fetchall()
        for row in rows:
            if JOB_ID_RE.fullmatch(row["id"]):
                shutil.rmtree(self.job_root / row["id"], ignore_errors=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "ContentStudioWorker/0.3.1"

    @property
    def worker(self) -> Worker:
        return self.server.worker  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: object) -> None:
        print(json.dumps({"http": redact(fmt % args)}), flush=True)

    def json_body(self) -> dict:
        length = int(self.headers.get("content-length", "0"))
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise WorkerError("body-invalid", "Request body is missing or too large", 413)
        try:
            value = json.loads(self.rfile.read(length))
        except json.JSONDecodeError as exc:
            raise WorkerError("body-invalid", "Request body must be JSON") from exc
        if not isinstance(value, dict):
            raise WorkerError("body-invalid", "Request body must be an object")
        return value

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_error(self, exc: Exception) -> None:
        if isinstance(exc, WorkerError):
            self.send_json(exc.status, {"ok": False, "code": exc.code, "error": str(exc)})
        else:
            self.send_json(500, {"ok": False, "code": "worker-error", "error": "Worker request failed"})

    def do_POST(self) -> None:
        try:
            self.worker.authenticate(self.headers.get("authorization", ""))
            if self.path != "/v1/jobs":
                raise WorkerError("not-found", "Route was not found", 404)
            payload = self.worker.submit(self.json_body())
            self.send_json(HTTPStatus.ACCEPTED, payload)
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)

    def do_GET(self) -> None:
        try:
            self.worker.authenticate(self.headers.get("authorization", ""))
            parts = [unquote(part) for part in self.path.split("?")[0].split("/") if part]
            if parts[:2] != ["v1", "jobs"] or len(parts) not in {3, 5}:
                raise WorkerError("not-found", "Route was not found", 404)
            if len(parts) == 3:
                self.send_json(200, self.worker.get_job(parts[2]))
                return
            if parts[3] != "files":
                raise WorkerError("not-found", "Route was not found", 404)
            path, item = self.worker.file_path(parts[2], parts[4])
            self.send_response(200)
            self.send_header("content-type", "application/octet-stream")
            self.send_header("content-disposition", f'attachment; filename="{Path(item["path"]).name}"')
            self.send_header("content-length", str(path.stat().st_size))
            self.end_headers()
            with path.open("rb") as handle:
                shutil.copyfileobj(handle, self.wfile)
        except Exception as exc:  # noqa: BLE001
            self.handle_error(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("CONTENT_STUDIO_WORKER_PORT", "8111")))
    args = parser.parse_args()
    worker = Worker()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.worker = worker  # type: ignore[attr-defined]
    print(json.dumps({"ok": True, "service": "content-studio-worker", "version": VERSION, "port": args.port}), flush=True)
    try:
        server.serve_forever(poll_interval=0.5)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
