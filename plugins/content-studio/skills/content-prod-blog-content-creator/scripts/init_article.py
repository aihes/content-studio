#!/usr/bin/env python3
"""Create a deterministic Markdown article scaffold."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


SKILL_NAME = "content-prod-blog-content-creator"


def default_output() -> Path:
    configured = os.environ.get("CONTENT_STUDIO_OUTPUT_DIR")
    if configured:
        return Path(configured).expanduser().resolve() / "article.md"
    return (Path.cwd() / "outputs" / "content-studio" / SKILL_NAME / "article.md").resolve()


def render(title: str, kind: str) -> str:
    if kind == "tutorial":
        sections = ["要解决的问题", "最短可运行路径", "原理与边界", "验证方法", "常见问题", "总结"]
    elif kind == "essay":
        sections = ["开场", "中心观点", "论证", "反例与边界", "结语"]
    else:
        sections = ["问题与背景", "中心判断", "证据与分析", "替代解释与边界", "对读者意味着什么"]
    body = [f"# {title}", "", "<!-- 在这里写一句能让目标读者立即理解文章价值的开场。 -->", ""]
    for section in sections:
        body.extend([f"## {section}", "", "<!-- 写作内容；关键事实附来源。 -->", ""])
    body.extend(["## 来源", "", "- <!-- 来源标题，发布日期，URL -->", ""])
    return "\n".join(body)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True)
    parser.add_argument("--kind", choices=("tutorial", "analysis", "essay"), default="analysis")
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output = args.output.expanduser().resolve() if args.output else default_output()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(args.title.strip(), args.kind), encoding="utf-8")
    print(json.dumps({"ok": True, "output": str(output), "kind": args.kind}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
