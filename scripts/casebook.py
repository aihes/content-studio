#!/usr/bin/env python3
"""Initialize, finalize, validate, and summarize Content Studio casebooks."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import mimetypes
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "content-studio"
SKILLS_ROOT = PLUGIN / "skills"
SCHEMA_VERSION = "1"

SKILLS: tuple[tuple[str, str, str], ...] = (
    ("assets", "content-asset-img-image-styles", "教育插画风格选择与封面验证"),
    ("assets", "content-asset-search-media-assets", "有许可证的工作台素材搜索与选择"),
    ("assets", "content-asset-video-video-highlight-skill", "最终短片的双 Highlight 与 recap"),
    ("assets", "content-asset-x-toolkit", "OpenAI Developers X 帖子只读研究"),
    ("assets", "content-asset-youtube-toolkit", "OpenAI Codex 官方视频元数据与字幕检查"),
    ("ideas", "content-idea-living-minds-council", "公开与私有插件边界的多视角决策"),
    ("ideas", "content-idea-topic-discovery", "Content Studio 自说明选题发现与评分"),
    ("production", "content-prod-blog-content-creator", "从选题到成片的中文证据型文章"),
    ("production", "content-prod-img-ian-xiaohei-illustrations", "21 个 Skill 串联的小黑正文插图"),
    ("production", "content-prod-img-social-card-maker", "三张竖卡与微信双封面"),
    ("production", "content-prod-model3d-seed3d-model-generation", "通用机器人图片转 PBR GLB"),
    ("production", "content-prod-music-doubao-music-generation", "30 秒克制科技感纯音乐 BGM"),
    ("production", "content-prod-video-create-robot-circle-presenter", "Rhubarb 嘴型驱动的机器人讲解员"),
    ("production", "content-prod-video-gamified-tutorial-video", "收集证据晶体的关卡式教学片段"),
    ("production", "content-prod-video-high-quality-ai-short-video", "30 秒证据型 Content Studio 总片"),
    ("production", "content-prod-video-remotion-lottie-video", "研究到交付的代码驱动动效"),
    ("production", "content-prod-video-retro-pixel-explainer-video", "像素机器人穿越三个内容节点"),
    ("production", "content-prod-video-seedance-video-generation", "Seedance 生成的内容工作台镜头"),
    ("production", "content-prod-video-shape-morph-animation", "Skill 圆角图标变为播放按钮"),
    ("production", "content-prod-video-whiteboard-explainer-video", "Brief 到 QA 的白板解释"),
    ("production", "content-prod-voice-doubao-tts-generation", "统一中文旁白与增强母带"),
)

SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|secret|token|cookie|authorization)\s*[:=]\s*[^\s\"']+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{12,}"),
    re.compile(r"(?i)(x-ak|accesskey|secretaccesskey)[A-Za-z0-9._~+/=-]{8,}"),
)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def safe_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def ffprobe(path: Path) -> dict[str, Any]:
    process = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if process.returncode:
        return {"ok": False, "error": "ffprobe failed"}
    data = json.loads(process.stdout)
    data["ok"] = True
    return data


def image_probe(path: Path) -> dict[str, Any]:
    try:
        from PIL import Image

        with Image.open(path) as image:
            return {"ok": True, "width": image.width, "height": image.height, "mode": image.mode}
    except Exception as exc:  # pragma: no cover - runtime evidence
        return {"ok": False, "error": type(exc).__name__}


def artifact(path: Path, root: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    item: dict[str, Any] = {
        "path": relative(path, root),
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "media_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
    }
    if suffix in {".mp4", ".mov", ".mp3", ".wav", ".m4a", ".ogg"}:
        item["probe"] = ffprobe(path)
    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        item["probe"] = image_probe(path)
    elif suffix == ".glb":
        item["probe"] = {"ok": path.read_bytes()[:4] == b"glTF", "magic": "glTF" if path.read_bytes()[:4] == b"glTF" else "invalid"}
    return item


def iter_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(path for path in directory.rglob("*") if path.is_file() and not path.is_symlink())


def init(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    source_commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "casebook_id": "content-studio-self-demo-20260808",
        "title": "Content Studio：一个插件如何完成从选题到成片",
        "language": "zh-CN",
        "source_commit": source_commit,
        "created_at": utc_now(),
        "status": "in_progress",
        "cases": [
            {"category": category, "skill": skill, "title": title, "status": "not_run"}
            for category, skill, title in SKILLS
        ],
    }
    write_json(root / "manifest.json", manifest)
    write_json(
        root / "budget.json",
        {
            "currency": "CNY",
            "soft_limit": 50.0,
            "policy": "TTS、音乐、Seed3D、Seedance 各最多一次付费提交；不自动重试。",
            "estimated_total": 0.0,
            "actual_total": None,
            "providers": [],
        },
    )
    write_text(
        root / "shared" / "brief.md",
        """# 统一案例 Brief

主题：Content Studio：一个插件如何完成从选题到成片

- 目标读者：希望用 Codex 进行内容研究和生产的中文创作者。
- 核心判断：Skill 的价值不只是提示词，而是把输入、证据、运行时、产物和 QA 变成可复核合同。
- 叙事主线：素材研究 → 选题 → 写作与视觉 → 音频与专项视频 → 总片 → Highlight 与复盘。
- 视觉方向：纸白、炭黑、克制蓝与安全橙；信息优先，不做模板化紫蓝渐变。
- 输出边界：不发布、不登录、不提交凭据、第三方完整媒体或原始 Provider 响应。
""",
    )
    write_text(
        root / "shared" / "voiceover.txt",
        """一个好用的内容插件，不是二十一个提示词堆在一起。
它先找到可信素材，再把选题、写作、图片、声音和视频串成一条流水线。
每一步都有明确输入、真实输出和可复核的质量检查。
Content Studio 的目标很简单：从灵感到成片，过程可见，结果可验。""",
    )
    write_text(
        root / "shared" / "sources.md",
        """# 固定公开来源

- 仓库源码：https://github.com/aihes/content-studio
- X：https://x.com/openaidevs/status/2041247305286996373
- YouTube：https://www.youtube.com/watch?v=HFM3se4lNiw
- Pexels：https://www.pexels.com/video/flatlay-office-table-6177796/
""",
    )
    for category, skill, title in SKILLS:
        case = root / "cases" / skill
        for child in ("input", "output", "qa", "logs"):
            (case / child).mkdir(parents=True, exist_ok=True)
        write_text(
            case / "README.md",
            f"# {skill}\n\n- 类别：{category}\n- 案例：{title}\n- 状态：not_run\n",
        )
        write_text(
            case / "input" / "prompt.md",
            f"使用 `${skill}` 完成案例“{title}”。所有文件写入当前案例目录，保留输入、输出与 QA，不发布内容。",
        )
    print(json.dumps({"ok": True, "root": str(root), "cases": len(SKILLS)}, ensure_ascii=False))


def finalize(root: Path, skill: str, status: str, execution_kind: str, note: str) -> None:
    valid = {item[1] for item in SKILLS}
    if skill not in valid:
        raise SystemExit(f"unknown skill: {skill}")
    case = root / "cases" / skill
    if not case.is_dir():
        raise SystemExit(f"case directory is missing: {case}")
    command_path = case / "command.json"
    provider_path = case / "provider.json"
    error_path = case / "error.txt"
    commands = json.loads(command_path.read_text(encoding="utf-8")) if command_path.exists() else []
    provider = json.loads(provider_path.read_text(encoding="utf-8")) if provider_path.exists() else {
        "mode": "local",
        "called": False,
        "billable": False,
        "attempts": 0,
    }
    result = {
        "schema_version": SCHEMA_VERSION,
        "case_id": skill,
        "skill": skill,
        "execution_kind": execution_kind,
        "status": status,
        "finished_at": utc_now(),
        "inputs": [artifact(path, root) for path in iter_files(case / "input")],
        "commands": commands,
        "outputs": [artifact(path, root) for path in iter_files(case / "output")],
        "qa_artifacts": [artifact(path, root) for path in iter_files(case / "qa")],
        "provider": provider,
        "note": note,
        "errors": [safe_text(error_path).strip()] if error_path.exists() and safe_text(error_path).strip() else [],
    }
    write_json(case / "result.json", result)
    write_text(
        case / "README.md",
        f"# {skill}\n\n- 状态：`{status}`\n- 执行类型：`{execution_kind}`\n- 输入文件：{len(result['inputs'])}\n- 输出文件：{len(result['outputs'])}\n- QA 文件：{len(result['qa_artifacts'])}\n- 说明：{note}\n",
    )
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for item in manifest["cases"]:
        if item["skill"] == skill:
            item["status"] = status
            item["result"] = f"cases/{skill}/result.json"
            break
    terminal = {"pass", "partial", "fail", "blocked"}
    if all(item["status"] in terminal for item in manifest["cases"]):
        manifest["status"] = "complete"
        manifest["completed_at"] = utc_now()
    write_json(manifest_path, manifest)
    print(json.dumps({"ok": True, "skill": skill, "status": status}, ensure_ascii=False))


def record_command(root: Path, skill: str, label: str, argv: list[str], exit_code: int) -> None:
    valid = {item[1] for item in SKILLS}
    if skill not in valid:
        raise SystemExit(f"unknown skill: {skill}")
    path = root / "cases" / skill / "command.json"
    commands = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    commands.append({"label": label, "argv": argv, "exit_code": exit_code})
    write_json(path, commands)
    print(json.dumps({"ok": True, "skill": skill, "commands": len(commands)}, ensure_ascii=False))


def scan_secrets(root: Path) -> list[str]:
    errors: list[str] = []
    for path in iter_files(root):
        if path.stat().st_size > 2_000_000 or path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mp3", ".wav", ".glb", ".zip"}:
            continue
        text = safe_text(path)
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"sensitive pattern in {relative(path, root)}")
                break
    return errors


def validate(root: Path, summary_only: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    manifest_path = root / "manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["manifest.json is missing"]}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = [item[1] for item in SKILLS]
    actual = [item.get("skill") for item in manifest.get("cases", [])]
    if actual != expected:
        errors.append("manifest does not list the canonical 21 skills exactly once and in order")
    terminal = {"pass", "partial", "fail", "blocked"}
    if any(item.get("status") not in terminal for item in manifest.get("cases", [])):
        errors.append("manifest contains a non-terminal case")
    if not summary_only:
        for skill in expected:
            result_path = root / "cases" / skill / "result.json"
            if not result_path.exists():
                errors.append(f"missing result: {skill}")
                continue
            result = json.loads(result_path.read_text(encoding="utf-8"))
            required = {"schema_version", "case_id", "skill", "execution_kind", "status", "inputs", "commands", "outputs", "qa_artifacts", "provider", "errors"}
            missing = sorted(required - result.keys())
            if missing:
                errors.append(f"result schema missing {','.join(missing)}: {skill}")
            if result.get("skill") != skill:
                errors.append(f"result skill mismatch: {skill}")
            if result.get("status") not in terminal:
                errors.append(f"non-terminal result: {skill}")
            for collection in ("inputs", "outputs", "qa_artifacts"):
                for item in result.get(collection, []):
                    path = root / item.get("path", "")
                    if not path.is_file():
                        errors.append(f"missing artifact: {item.get('path')}")
                    elif sha256(path) != item.get("sha256"):
                        errors.append(f"hash mismatch: {item.get('path')}")
                    elif isinstance(item.get("probe"), dict) and item["probe"].get("ok") is not True:
                        errors.append(f"media probe failed: {item.get('path')}")
        budget_path = root / "budget.json"
        if not budget_path.is_file():
            errors.append("budget.json is missing")
        else:
            budget = json.loads(budget_path.read_text(encoding="utf-8"))
            if float(budget.get("estimated_total", 999)) > float(budget.get("soft_limit", 0)):
                errors.append("estimated provider budget exceeds the soft limit")
        for skill in (
            "content-prod-voice-doubao-tts-generation",
            "content-prod-music-doubao-music-generation",
            "content-prod-model3d-seed3d-model-generation",
            "content-prod-video-seedance-video-generation",
        ):
            provider_path = root / "cases" / skill / "provider.json"
            if not provider_path.is_file() or json.loads(provider_path.read_text(encoding="utf-8")).get("attempts") != 1:
                errors.append(f"paid provider attempt count is not exactly one: {skill}")
        license_path = root / "cases/content-asset-search-media-assets/output/selected-pexels/asset-manifest.json"
        if not license_path.is_file():
            errors.append("selected Pexels license manifest is missing")
        else:
            license_data = json.loads(license_path.read_text(encoding="utf-8"))
            if not license_data.get("license") or not license_data.get("license_url"):
                errors.append("selected Pexels asset is missing license metadata")
    else:
        results_path = root / "results.json"
        if not results_path.is_file():
            errors.append("results.json is missing from lightweight summary")
        else:
            results = json.loads(results_path.read_text(encoding="utf-8"))
            if [item.get("skill") for item in results] != expected:
                errors.append("lightweight results do not list the canonical 21 skills exactly once")
        summary_size = sum(path.stat().st_size for path in iter_files(root))
        if summary_size >= 5 * 1024 * 1024:
            errors.append("lightweight summary is 5 MB or larger")
    errors.extend(scan_secrets(root))
    return {
        "ok": not errors,
        "case_count": len(actual),
        "status_counts": {
            status: sum(1 for item in manifest.get("cases", []) if item.get("status") == status)
            for status in ("pass", "partial", "fail", "blocked", "not_run")
        },
        "errors": errors,
    }


def build_report(root: Path, docs: Path | None) -> None:
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    rows: list[dict[str, str]] = []
    for item in manifest["cases"]:
        skill = item["skill"]
        result_path = root / "cases" / skill / "result.json"
        result = json.loads(result_path.read_text(encoding="utf-8")) if result_path.exists() else {}
        output_paths = [entry.get("path", "") for entry in result.get("outputs", [])]
        preferred = next(
            (path for name in ("final-delivery.mp4", "final.mp4", "robot-presenter-8s.mp4", "index.html", ".glb", ".wav", ".png") for path in output_paths if name in path),
            output_paths[0] if output_paths else "",
        )
        rows.append(
            {
                "category": item["category"],
                "skill": skill,
                "title": item["title"],
                "status": result.get("status", item.get("status", "not_run")),
                "note": result.get("note", ""),
                "output_count": str(len(result.get("outputs", []))),
                "primary_output": preferred,
            }
        )
    table = ["| 类别 | Skill | 状态 | 输出 | 案例 |", "|---|---|---:|---:|---|"]
    for row in rows:
        table.append(f"| {row['category']} | `{row['skill']}` | {row['status']} | {row['output_count']} | {row['title']} |")
    readme = "\n".join(
        [
            "# Content Studio 21-Skill 自说明案例库",
            "",
            "主题：一个插件如何完成从选题到成片。完整媒体位于 Git 忽略的本地 casebook；本目录只保留脱敏结果与轻量预览。",
            "",
            *table,
            "",
            "状态语义：`pass` 为真实本地或 Provider 结果通过；`partial` 为已执行但外部依赖未完成；`fail` 为实现错误；`blocked` 为缺少明确外部条件。",
        ]
    )
    write_text(root / "README.md", readme)
    cards = []
    for row in rows:
        output_link = f"<a href='../{html.escape(row['primary_output'])}'>打开代表输出</a>" if row["primary_output"] else ""
        cards.append(
            "<article data-category='{category}' data-status='{status}'><span>{category}</span><h2>{skill}</h2><strong>{status}</strong><p>{title}</p><small>{note}</small><nav><a href='../cases/{skill}/README.md'>案例说明</a>{output_link}</nav></article>".format(
                output_link=output_link,
                **{key: html.escape(value) for key, value in row.items() if key not in {"output_count", "primary_output"}}
            )
        )
    page = """<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Content Studio Casebook</title><style>
body{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;margin:0;background:#f5f2ea;color:#171717}main{max-width:1180px;margin:auto;padding:64px 28px}h1{font-size:48px;letter-spacing:-2px;margin-bottom:8px}.lead{max-width:720px;color:#555}.filters{display:flex;gap:8px;flex-wrap:wrap;margin-top:28px}button{background:transparent;border:1px solid #171717;padding:8px 12px;cursor:pointer}button.active{background:#171717;color:#fff}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-top:24px}article{background:#fff;border:1px solid #d8d3c7;padding:22px;min-height:220px}article span{font:12px monospace;color:#1261a0}article h2{font:17px monospace;overflow-wrap:anywhere}article strong{display:inline-block;padding:4px 8px;border:1px solid #171717}small{display:block;margin-top:16px;color:#666;line-height:1.5}nav{display:flex;gap:16px;margin-top:20px}a{color:#1261a0}</style></head><body><main><h1>21 Skills. One visible pipeline.</h1><p class='lead'>Content Studio：一个插件如何完成从选题到成片。每张卡片对应一个真实终态案例，可直接打开本地代表输出。</p><div class='filters'><button class='active' data-key='all'>全部</button><button data-key='assets'>Assets</button><button data-key='ideas'>Ideas</button><button data-key='production'>Production</button><button data-key='pass'>Pass</button><button data-key='partial'>Partial</button><button data-key='fail'>Fail</button><button data-key='blocked'>Blocked</button></div><section class='grid'>__CARDS__</section></main><script>document.querySelectorAll('button').forEach(button=>button.onclick=()=>{document.querySelectorAll('button').forEach(item=>item.classList.remove('active'));button.classList.add('active');const key=button.dataset.key;document.querySelectorAll('article').forEach(card=>card.hidden=key!=='all'&&card.dataset.category!==key&&card.dataset.status!==key)})</script></body></html>""".replace("__CARDS__", "".join(cards))
    write_text(root / "report" / "index.html", page)
    if docs:
        docs.mkdir(parents=True, exist_ok=True)
        preview_sources = {
            "contact-sheet": root / "report/contact-sheet.webp",
            "image-styles": root / "cases/content-asset-img-image-styles/output/cover-educational.png",
            "ian-illustration": root / "cases/content-prod-img-ian-xiaohei-illustrations/output/21-skill-pipeline-illustration.png",
            "social-card": root / "cases/content-prod-img-social-card-maker/output/rendered/01-card-1.png",
            "seed3d": root / "cases/content-prod-model3d-seed3d-model-generation/output/preview/content-studio-robot-contact-sheet.png",
            "seedance": root / "cases/content-prod-video-seedance-video-generation/qa/seedance-mid.png",
            "final-video": root / "cases/content-prod-video-high-quality-ai-short-video/qa/final-mid.png",
        }
        preview_lines = ["## 轻量预览"]
        from PIL import Image
        for name, source in preview_sources.items():
            if not source.is_file():
                continue
            target = docs / "previews" / f"{name}.webp"
            target.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(source) as image:
                image = image.convert("RGB")
                image.thumbnail((720, 720), Image.Resampling.LANCZOS)
                image.save(target, "WEBP", quality=76, method=6)
            preview_lines.append(f"![{name}](previews/{name}.webp)")
        write_text(docs / "README.md", readme + "\n\n" + "\n\n".join(preview_lines))
        portable = dict(manifest)
        portable.pop("source_path", None)
        portable.pop("source_commit", None)
        portable["source_reference"] = "The Git commit containing this summary and the local result hashes."
        write_json(docs / "manifest.json", portable)
        summaries = []
        for row in rows:
            summaries.append({key: row[key] for key in ("category", "skill", "title", "status", "note", "output_count")})
        write_json(docs / "results.json", summaries)
    print(json.dumps({"ok": True, "rows": len(rows), "docs": str(docs) if docs else None}, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    p.add_argument("root", type=Path)
    p = sub.add_parser("finalize")
    p.add_argument("root", type=Path)
    p.add_argument("--skill", required=True)
    p.add_argument("--status", choices=["pass", "partial", "fail", "blocked"], required=True)
    p.add_argument("--execution-kind", choices=["agent", "script", "hybrid"], required=True)
    p.add_argument("--note", required=True)
    p = sub.add_parser("record")
    p.add_argument("root", type=Path)
    p.add_argument("--skill", required=True)
    p.add_argument("--label", required=True)
    p.add_argument("--exit-code", type=int, default=0)
    p.add_argument("argv", nargs="+")
    p = sub.add_parser("validate")
    p.add_argument("root", type=Path)
    p.add_argument("--summary-only", action="store_true")
    p = sub.add_parser("report")
    p.add_argument("root", type=Path)
    p.add_argument("--docs", type=Path)
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if args.command == "init":
        init(root)
    elif args.command == "finalize":
        finalize(root, args.skill, args.status, args.execution_kind, args.note)
    elif args.command == "record":
        record_command(root, args.skill, args.label, args.argv, args.exit_code)
    elif args.command == "validate":
        result = validate(root, args.summary_only)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1
    elif args.command == "report":
        build_report(root, args.docs.expanduser().resolve() if args.docs else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
