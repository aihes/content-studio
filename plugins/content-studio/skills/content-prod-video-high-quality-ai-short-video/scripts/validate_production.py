#!/usr/bin/env python3
"""Validate research, preproduction, delivery, and publish gates."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any


STAGE_LEVEL = {"research": 1, "preproduction": 2, "delivery": 3, "publish": 4}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
SCORE_KEYS = (
    "audienceValue",
    "conflictStrength",
    "evidenceQuality",
    "visualPotential",
    "timeliness",
)
FINAL_SCORE_KEYS = (
    "hook",
    "credibility",
    "informationDensity",
    "mobileReadability",
    "visualFinish",
)

STANDARD_PATHS: dict[str, str] = {
    "topicBrief": "topic-brief.md",
    "evidenceMap": "evidence-map.md",
    "voiceover": "voiceover.txt",
    "shotPlan": "shot-plan.md",
    "preproductionKeyframes": "preproduction/keyframes",
    "finalVideo": "out/final.mp4",
    "subtitles": "subtitles/final/final.srt",
    "coverVertical": "out/cover-vertical.png",
    "cover4x3": "out/cover-4x3.png",
    "encodedFrames": "qa/encoded-frames",
    "verification": "qa/verification.md",
    "geminiFirstPass": "review/gemini-first-pass.json",
    "geminiFinal": "review/gemini-final.json",
    "publishPackage": "publish/publish-package.md",
}

MANIFEST_ALIASES: dict[str, tuple[str, ...]] = {
    "topicBrief": ("topicBrief", "brief"),
    "evidenceMap": ("evidenceMap",),
    "voiceover": ("voiceover", "voiceoverScript"),
    "shotPlan": ("shotPlan", "storyboard"),
    "preproductionKeyframes": ("preproductionKeyframes",),
    "finalVideo": ("finalVideo",),
    "subtitles": ("subtitles",),
    "coverVertical": ("coverVertical", "cover"),
    "cover4x3": ("cover4x3",),
    "encodedFrames": ("encodedFrames",),
    "verification": ("verification",),
    "geminiFirstPass": ("geminiFirstPass",),
    "geminiFinal": ("geminiFinal",),
    "publishPackage": ("publishPackage",),
}

LEGACY_PATHS: dict[str, tuple[str, ...]] = {
    "topicBrief": ("video_brief.md",),
    "voiceover": ("audio/voiceover.txt",),
    "shotPlan": ("preproduction/shot-design.md",),
    "preproductionKeyframes": ("qa/keyframes",),
    "subtitles": ("subtitles/final/*.srt",),
    "coverVertical": ("out/cover-vertical.png",),
    "cover4x3": ("out/cover-4x3.png",),
    "encodedFrames": ("qa/encoded-frames",),
    "verification": ("qa/verification.md",),
    "geminiFirstPass": ("qa/gemini-review-v1.json",),
    "geminiFinal": ("qa/gemini-final-gate.json",),
    "publishPackage": ("out/publish-package.md",),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate an AI short-video production.")
    parser.add_argument("production", type=Path)
    parser.add_argument(
        "--stage",
        choices=tuple(STAGE_LEVEL),
        default="delivery",
    )
    parser.add_argument(
        "--compat",
        action="store_true",
        help="Resolve known legacy whiteboard paths without waiving quality gates.",
    )
    parser.add_argument(
        "--skip-media-check",
        action="store_true",
        help="Skip ffprobe and full decode. Intended only for tests or structural audits.",
    )
    parser.add_argument("--json-output", type=Path)
    return parser.parse_args()


class Validator:
    def __init__(
        self,
        root: Path,
        *,
        stage: str,
        compat: bool,
        skip_media_check: bool,
    ) -> None:
        self.root = root.expanduser().resolve()
        self.stage = stage
        self.compat = compat
        self.skip_media_check = skip_media_check
        self.checks: list[dict[str, Any]] = []
        self.warnings: list[str] = []
        self.resolved: dict[str, str | None] = {}
        self.manifest: dict[str, Any] = {}

    @property
    def level(self) -> int:
        return STAGE_LEVEL[self.stage]

    def add(self, name: str, ok: bool, message: str) -> bool:
        self.checks.append({"name": name, "ok": bool(ok), "message": message})
        return bool(ok)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def load_manifest(self) -> bool:
        path = self.root / "production.json"
        if not path.is_file():
            return self.add("production_manifest", False, "missing production.json")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return self.add("production_manifest", False, f"invalid production.json: {exc}")
        if not isinstance(data, dict):
            return self.add("production_manifest", False, "production.json must be an object")
        self.manifest = data
        return self.add("production_manifest", True, "production.json loaded")

    def _safe_path(self, relative: str) -> Path | None:
        candidate = (self.root / relative).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError:
            self.warn(f"ignored artifact outside production root: {relative}")
            return None
        return candidate

    def _first_glob(self, pattern: str) -> Path | None:
        matches = sorted(self.root.glob(pattern))
        return next((path.resolve() for path in matches if path.exists()), None)

    def resolve_artifact(self, key: str) -> Path | None:
        candidates: list[tuple[str, bool]] = []
        artifacts = self.manifest.get("artifacts", {})
        if isinstance(artifacts, dict):
            for alias in MANIFEST_ALIASES.get(key, (key,)):
                value = artifacts.get(alias)
                if isinstance(value, str) and value.strip():
                    candidates.append((value, False))
        candidates.append((STANDARD_PATHS[key], False))
        if self.compat:
            candidates.extend((value, True) for value in LEGACY_PATHS.get(key, ()))

        for value, legacy in candidates:
            if "*" in value or "?" in value or "[" in value:
                path = self._first_glob(value)
            else:
                path = self._safe_path(value)
                if path is not None and not path.exists():
                    path = None
            if path is not None:
                relative = path.relative_to(self.root).as_posix()
                self.resolved[key] = relative
                if legacy:
                    self.warn(f"legacy path mapped for {key}: {relative}")
                return path
        self.resolved[key] = None
        return None

    @staticmethod
    def _nonempty(path: Path | None) -> bool:
        return bool(path and path.is_file() and path.stat().st_size > 0)

    @staticmethod
    def _text_ready(
        path: Path | None,
        *,
        minimum_characters: int = 1,
        reject_placeholders: bool = True,
    ) -> bool:
        if not Validator._nonempty(path) or path is None:
            return False
        text = path.read_text(encoding="utf-8", errors="replace")
        compact = re.sub(r"\s+", "", text)
        if len(compact) < minimum_characters:
            return False
        if reject_placeholders and re.search(r"待填写|待验证|待执行|待核对", text):
            return False
        return True

    @staticmethod
    def _images(path: Path | None) -> list[Path]:
        if path is None or not path.is_dir():
            return []
        return sorted(
            item
            for item in path.rglob("*")
            if item.is_file() and item.suffix.lower() in IMAGE_EXTENSIONS
        )

    def validate_research(self) -> None:
        topic_brief = self.resolve_artifact("topicBrief")
        evidence_map = self.resolve_artifact("evidenceMap")
        topic_ready = self._text_ready(topic_brief, minimum_characters=100)
        self.add(
            "topic_brief",
            topic_ready,
            "topic brief is complete and contains no unresolved placeholders"
            if topic_ready
            else "topic brief is missing, too short, or contains unresolved placeholders",
        )
        evidence_ok = self._text_ready(evidence_map, minimum_characters=60)
        self.add(
            "evidence_map",
            evidence_ok,
            "evidence map is complete and contains no unresolved placeholders"
            if evidence_ok
            else "evidence map is missing, too short, or contains unresolved placeholders",
        )
        if evidence_ok and evidence_map is not None:
            text = evidence_map.read_text(encoding="utf-8", errors="replace")
            blocked = bool(re.search(r"\|\s*blocked\s*\|", text, flags=re.IGNORECASE))
            self.add(
                "evidence_rows_resolved",
                not blocked,
                "no evidence-map row remains blocked" if not blocked else "evidence-map contains blocked rows",
            )

        gates = self.manifest.get("qualityGates", {})
        scorecard = gates.get("topicScorecard", {}) if isinstance(gates, dict) else {}
        values: list[float] = []
        valid = isinstance(scorecard, dict)
        if valid:
            for key in SCORE_KEYS:
                value = scorecard.get(key)
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not 1 <= value <= 5:
                    valid = False
                    break
                values.append(float(value))
        computed_total = sum(values) if valid else 0
        declared_total = scorecard.get("total") if isinstance(scorecard, dict) else None
        total_matches = isinstance(declared_total, (int, float)) and abs(
            float(declared_total) - computed_total
        ) < 0.001
        threshold = (
            valid
            and total_matches
            and computed_total >= 20
            and float(scorecard["evidenceQuality"]) >= 4
        )
        self.add(
            "topic_scorecard",
            threshold,
            (
                f"topic score {computed_total:g}/25; evidence "
                f"{scorecard.get('evidenceQuality', 'missing')}/5"
            ),
        )

    def validate_preproduction(self) -> None:
        voiceover = self.resolve_artifact("voiceover")
        shot_plan = self.resolve_artifact("shotPlan")
        keyframe_dir = self.resolve_artifact("preproductionKeyframes")
        voiceover_ready = self._text_ready(voiceover, minimum_characters=120)
        shot_plan_ready = self._text_ready(shot_plan, minimum_characters=100)
        self.add(
            "voiceover",
            voiceover_ready,
            "voiceover is complete, substantial, and contains no placeholders"
            if voiceover_ready
            else "voiceover is missing, too short, or contains unresolved placeholders",
        )
        self.add(
            "shot_plan",
            shot_plan_ready,
            "shot plan is complete and contains no unresolved placeholders"
            if shot_plan_ready
            else "shot plan is missing, too short, or contains unresolved placeholders",
        )
        keyframes = self._images(keyframe_dir)
        self.add(
            "preproduction_keyframes",
            len(keyframes) >= 3,
            f"{len(keyframes)} representative keyframe(s); require at least 3",
        )
        gates = self.manifest.get("qualityGates", {})
        approved = isinstance(gates, dict) and gates.get("preproductionApproved") is True
        self.add(
            "preproduction_approval",
            approved,
            "preproductionApproved is true" if approved else "preproductionApproved must be true",
        )

    @staticmethod
    def _load_json(path: Path | None) -> Any:
        if path is None or not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    @staticmethod
    def _raw_review_text(data: Any) -> str:
        if not isinstance(data, dict):
            return ""
        choices = data.get("choices")
        if not isinstance(choices, list):
            return ""
        parts: list[str] = []
        for choice in choices:
            if not isinstance(choice, dict):
                continue
            message = choice.get("message", {})
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                parts.append(message["content"])
        return "\n".join(parts)

    def _first_review_complete(self, path: Path | None) -> bool:
        data = self._load_json(path)
        if not isinstance(data, dict):
            return False
        raw = self._raw_review_text(data)
        if raw.strip():
            return True
        verdict = data.get("verdict")
        return (
            isinstance(verdict, str)
            and verdict.strip()
            and verdict.strip() != "待审"
            and bool(data.get("reviewedAt"))
        )

    @staticmethod
    def _extract_score(text: str, labels: tuple[str, ...]) -> float | None:
        for label in labels:
            pattern = rf"(?:\*\*)?{re.escape(label)}(?:\*\*)?\s*[：:]\s*(?:\*\*)?(\d+(?:\.\d+)?)\s*/\s*10"
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                return float(match.group(1))
        return None

    def _normalize_final_review(self, path: Path | None) -> tuple[str | None, dict[str, float | None], list[Any]]:
        data = self._load_json(path)
        if not isinstance(data, dict):
            return None, {}, ["invalid or missing review JSON"]

        if isinstance(data.get("verdict"), str):
            scores_obj = data.get("scores", {})
            scores = {
                key: (
                    float(scores_obj[key])
                    if isinstance(scores_obj, dict)
                    and isinstance(scores_obj.get(key), (int, float))
                    and not isinstance(scores_obj.get(key), bool)
                    else None
                )
                for key in FINAL_SCORE_KEYS
            }
            issues = data.get("blockingIssues", [])
            if not isinstance(issues, list):
                issues = ["blockingIssues must be an array"]
            return data["verdict"].strip(), scores, issues

        raw = self._raw_review_text(data)
        if not raw:
            return None, {}, ["review contains no readable result"]
        verdict = "通过" if re.search(r"最终(?:发布)?(?:结论|门禁)[\s\S]{0,80}通过", raw) else None
        scores = {
            "hook": self._extract_score(raw, ("钩子", "钩子强度")),
            "credibility": self._extract_score(raw, ("可信度",)),
            "informationDensity": self._extract_score(raw, ("信息密度",)),
            "mobileReadability": self._extract_score(raw, ("移动端可读性",)),
            "visualFinish": self._extract_score(raw, ("视觉完成度", "审美")),
        }
        return verdict, scores, []

    @staticmethod
    def _png_dimensions(path: Path) -> tuple[int, int] | None:
        try:
            with path.open("rb") as handle:
                header = handle.read(24)
        except OSError:
            return None
        if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", header[16:24])
        return None

    def _check_cover(self, key: str, expected: str) -> None:
        path = self.resolve_artifact(key)
        exists = self._nonempty(path)
        if not exists or path is None:
            self.add(key, False, f"missing {expected} cover")
            return
        dims = self._png_dimensions(path)
        if dims is None:
            self.add(key, True, f"{expected} cover exists; dimensions not inspected")
            return
        width, height = dims
        if expected == "vertical":
            valid = height > width and abs((width / height) - (9 / 16)) <= 0.03
        else:
            valid = abs((width / height) - (4 / 3)) <= 0.03
        self.add(key, valid, f"{expected} cover dimensions: {width}x{height}")

    def _validate_media(self, final_video: Path) -> None:
        if self.skip_media_check:
            self.warn("ffprobe and full decode skipped by --skip-media-check")
            self.add("media_probe", True, "media probe skipped for structural audit")
            self.add("full_decode", True, "full decode skipped for structural audit")
            return
        if shutil.which("ffprobe") is None or shutil.which("ffmpeg") is None:
            self.add("media_tools", False, "ffprobe and ffmpeg are required")
            return

        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(final_video),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if probe.returncode != 0:
            self.add("media_probe", False, f"ffprobe failed: {probe.stderr.strip()}")
        else:
            try:
                info = json.loads(probe.stdout)
            except json.JSONDecodeError as exc:
                self.add("media_probe", False, f"ffprobe returned invalid JSON: {exc}")
            else:
                streams = info.get("streams", [])
                video = next(
                    (item for item in streams if item.get("codec_type") == "video"),
                    {},
                )
                audio = next(
                    (item for item in streams if item.get("codec_type") == "audio"),
                    {},
                )
                duration_raw = info.get("format", {}).get("duration") or video.get("duration")
                try:
                    duration = float(duration_raw)
                except (TypeError, ValueError):
                    duration = 0
                try:
                    fps = float(Fraction(video.get("r_frame_rate", "0/1")))
                except (ValueError, ZeroDivisionError):
                    fps = 0
                color_values = {
                    str(video.get("color_space", "")).lower(),
                    str(video.get("color_primaries", "")).lower(),
                    str(video.get("color_transfer", "")).lower(),
                }
                format_config = self.manifest.get("format", {})
                if not isinstance(format_config, dict):
                    format_config = {}
                expected_width = format_config.get("width", 1080)
                expected_height = format_config.get("height", 1920)
                expected_fps = format_config.get("fps", 30)
                expected_duration = format_config.get("durationSeconds")
                expected_video_codec = format_config.get("videoCodec", "h264")
                expected_pixel_format = format_config.get("pixelFormat", "yuv420p")
                expected_color_space = str(format_config.get("colorSpace", "bt709")).lower()
                expected_audio_codec = format_config.get("audioCodec", "aac")
                declared_format_valid = all(
                    (
                        isinstance(expected_width, int) and expected_width > 0,
                        isinstance(expected_height, int) and expected_height > 0,
                        isinstance(expected_fps, (int, float))
                        and not isinstance(expected_fps, bool)
                        and expected_fps > 0,
                    )
                )
                duration_matches = 45 <= duration <= 90
                if (
                    isinstance(expected_duration, (int, float))
                    and not isinstance(expected_duration, bool)
                    and expected_duration > 0
                ):
                    # The Skill defaults to 45–90 seconds, but an explicitly
                    # declared production duration may be longer for a
                    # user-requested appendix or long-form platform cut.
                    duration_matches = abs(duration - float(expected_duration)) <= 0.5
                media_ok = declared_format_valid and all(
                    (
                        video.get("codec_name") == expected_video_codec,
                        video.get("width") == expected_width,
                        video.get("height") == expected_height,
                        abs(fps - float(expected_fps)) <= 0.01,
                        video.get("pix_fmt") == expected_pixel_format,
                        expected_color_space in color_values,
                        duration_matches,
                        audio.get("codec_name") == expected_audio_codec,
                    )
                )
                self.add(
                    "media_probe",
                    media_ok,
                    (
                        f"{video.get('width')}x{video.get('height')}, "
                        f"{fps:g} fps, {duration:.3f}s, "
                        f"{video.get('codec_name')}/{video.get('pix_fmt')}, "
                        f"audio={audio.get('codec_name')}, colors={sorted(color_values)}"
                    ),
                )

        decode = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(final_video), "-f", "null", "-"],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        self.add(
            "full_decode",
            decode.returncode == 0,
            "full decode passed" if decode.returncode == 0 else f"full decode failed: {decode.stderr.strip()}",
        )

    def validate_delivery(self) -> None:
        final_video = self.resolve_artifact("finalVideo")
        final_exists = self._nonempty(final_video)
        self.add("final_video", final_exists, "final video exists and is non-empty")

        subtitles = self.resolve_artifact("subtitles")
        subtitle_ok = self._nonempty(subtitles)
        if subtitle_ok and subtitles is not None:
            text = subtitles.read_text(encoding="utf-8", errors="replace")
            subtitle_ok = bool(re.search(r"\d{2}:\d{2}:\d{2}[,.]\d{3}\s+-->", text))
        self.add("final_subtitles", subtitle_ok, "final timed subtitles exist")

        self._check_cover("coverVertical", "vertical")
        self._check_cover("cover4x3", "4:3")

        encoded_dir = self.resolve_artifact("encodedFrames")
        encoded = self._images(encoded_dir)
        self.add(
            "encoded_frames",
            len(encoded) >= 8,
            f"{len(encoded)} encoded frame(s); require at least 8",
        )

        verification = self.resolve_artifact("verification")
        verification_ok = self._nonempty(verification)
        verification_text = ""
        if verification_ok and verification is not None:
            verification_text = verification.read_text(encoding="utf-8", errors="replace").lower()
        gates = self.manifest.get("qualityGates", {})
        technical_flag = isinstance(gates, dict) and gates.get("technicalVerified") is True
        technical_record = "ffprobe" in verification_text and (
            "ffmpeg" in verification_text
            or "完整解码" in verification_text
            or "full decode" in verification_text
        ) and "待执行" not in verification_text and "- [ ]" not in verification_text
        self.add(
            "technical_verification",
            verification_ok and technical_flag and technical_record,
            "technicalVerified is true and verification records probe/decode checks"
            if verification_ok and technical_flag and technical_record
            else "require technicalVerified=true and a completed probe/decode record",
        )

        first = self.resolve_artifact("geminiFirstPass")
        self.add(
            "gemini_first_pass",
            self._first_review_complete(first),
            "Gemini first-pass review is complete",
        )

        final = self.resolve_artifact("geminiFinal")
        verdict, scores, issues = self._normalize_final_review(final)
        score_ok = all(
            isinstance(scores.get(key), (int, float)) and float(scores[key]) >= 8
            for key in FINAL_SCORE_KEYS
        )
        final_ok = verdict == "通过" and score_ok and not issues
        score_text = ", ".join(f"{key}={scores.get(key)}" for key in FINAL_SCORE_KEYS)
        self.add(
            "gemini_final_gate",
            final_ok,
            f"verdict={verdict!r}; {score_text}; blockingIssues={len(issues)}",
        )

        package = self.resolve_artifact("publishPackage")
        package_ready = self._text_ready(package, minimum_characters=80)
        self.add(
            "publish_package",
            package_ready,
            "platform publish package is complete and contains no unresolved placeholders"
            if package_ready
            else "publish package is missing, too short, or contains unresolved placeholders",
        )

        if final_exists and final_video is not None:
            self._validate_media(final_video)

    def validate_publish(self) -> None:
        workflow = self.manifest.get("workflow", {})
        requested = isinstance(workflow, dict) and workflow.get("publishRequested") is True
        self.add(
            "explicit_publish_intent",
            requested,
            "publishRequested is true" if requested else "publishRequested must be true",
        )

        package = self.resolve_artifact("publishPackage")
        package_text = (
            package.read_text(encoding="utf-8", errors="replace")
            if self._nonempty(package) and package is not None
            else ""
        )
        placeholders = bool(re.search(r"待填写|待核对", package_text))
        self.add(
            "publish_package_complete",
            bool(package_text.strip()) and not placeholders,
            "publish package contains no unresolved placeholders",
        )

        scan_paths = [self.root / "production.json"]
        if package is not None:
            scan_paths.append(package)
        secret_pattern = re.compile(
            r"(?i)(voice[_-]?id|api[_-]?key|access[_-]?key|secret[_-]?key)\s*[\"']?\s*[:=]|\.modelhub\.keys"
        )
        hits: list[str] = []
        for path in scan_paths:
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if secret_pattern.search(text):
                hits.append(path.relative_to(self.root).as_posix())
        self.add(
            "shareable_privacy",
            not hits,
            "no secret or private voice identifier fields found"
            if not hits
            else f"sensitive field patterns found in: {', '.join(hits)}",
        )

    def run(self) -> dict[str, Any]:
        if not self.root.is_dir():
            self.add("production_root", False, f"not a directory: {self.root}")
        elif self.load_manifest():
            self.validate_research()
            if self.level >= STAGE_LEVEL["preproduction"]:
                self.validate_preproduction()
            if self.level >= STAGE_LEVEL["delivery"]:
                self.validate_delivery()
            if self.level >= STAGE_LEVEL["publish"]:
                self.validate_publish()

        ready = bool(self.checks) and all(item["ok"] for item in self.checks)
        return {
            "production": str(self.root),
            "stage": self.stage,
            "ready": ready,
            "checks": self.checks,
            "warnings": self.warnings,
            "resolvedArtifacts": self.resolved,
        }


def print_report(report: dict[str, Any]) -> None:
    status = "PASS" if report["ready"] else "FAIL"
    print(f"{status}: {report['stage']} gate for {report['production']}")
    for check in report["checks"]:
        marker = "OK" if check["ok"] else "BLOCK"
        print(f"[{marker}] {check['name']}: {check['message']}")
    for warning in report["warnings"]:
        print(f"[WARN] {warning}")


def main() -> int:
    args = parse_args()
    report = Validator(
        args.production,
        stage=args.stage,
        compat=args.compat,
        skip_media_check=args.skip_media_check,
    ).run()
    print_report(report)
    if args.json_output:
        args.json_output.expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        args.json_output.expanduser().resolve().write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
