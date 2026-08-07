#!/usr/bin/env python3
"""Build a self-contained local HTML review page for Agent Workshop assets."""

from __future__ import annotations

import argparse
import html
import json
import os
from pathlib import Path


def find_repo_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / "2d-assets" / "retro-pixel" / "agent-workshop" / "asset-manifest.json").is_file():
            return path
    raise FileNotFoundError("Could not locate Agent Workshop asset manifest")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    repo = find_repo_root(Path.cwd().resolve())
    library = repo / "2d-assets" / "retro-pixel" / "agent-workshop"
    manifest = json.loads((library / "asset-manifest.json").read_text(encoding="utf-8"))
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    cards = []
    for asset in manifest["assets"]:
        preview = asset.get("preview")
        if not preview:
            continue
        preview_path = library / preview
        relative = os.path.relpath(preview_path, output.parent)
        animation = asset.get("animation", {})
        stats = ""
        if animation:
            stats = f"{animation['frame_count']} frames · {animation['fps']} FPS · pivot {animation['pivot'][0]},{animation['pivot'][1]}"
        cards.append(
            "<article class='card' data-status='{}'><div class='stage'><img src='{}' alt='{}'></div>"
            "<h2>{}</h2><p class='status'>{}</p><p>{}</p><p>{}</p></article>".format(
                html.escape(asset["status"]),
                html.escape(relative),
                html.escape(asset["id"]),
                html.escape(asset["id"]),
                html.escape(asset["status"]),
                html.escape(stats),
                html.escape(" / ".join(asset.get("usage", []))),
            )
        )

    document = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Agent Workshop Pixel Assets</title><style>
:root{color-scheme:dark;font-family:ui-sans-serif,-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;background:#171c20;color:#f2efe7}
body{margin:0;padding:48px;background:linear-gradient(180deg,#171c20,#242b30)}header{max-width:1200px;margin:auto auto 32px}h1{font-size:42px;margin:0 0 10px}header p{color:#b9c2c1;font-size:18px}.filters{display:flex;gap:10px;margin-top:20px}.filters button{border:1px solid #526b78;background:#242b30;color:#d9e0de;padding:10px 16px;border-radius:4px;cursor:pointer}.grid{max-width:1200px;margin:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:18px}.card{background:#20272b;border:1px solid #3d494f;padding:16px}.stage{height:250px;display:grid;place-items:center;background-color:#111619;background-image:linear-gradient(45deg,#20282c 25%,transparent 25%),linear-gradient(-45deg,#20282c 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#20282c 75%),linear-gradient(-45deg,transparent 75%,#20282c 75%);background-size:24px 24px;background-position:0 0,0 12px,12px -12px,-12px 0;overflow:hidden}.stage img{max-width:100%;max-height:100%;object-fit:contain;image-rendering:pixelated}.card h2{font-size:18px;margin:14px 0 8px;color:#e8ece8}.card p{color:#aeb9b8;line-height:1.5;margin:5px 0}.status{color:#72d7df!important;text-transform:uppercase;font-size:12px;letter-spacing:.08em}.hidden{display:none}
</style></head><body><header><h1>Agent Workshop Pixel Assets</h1><p>低饱和复古未来主义像素素材。正式成片默认只选 production。</p><div class="filters"><button data-filter="all">全部</button><button data-filter="production">Production</button><button data-filter="legacy">Legacy</button><button data-filter="legacy_review_required">需复核</button></div></header><main class="grid">""" + "".join(cards) + """</main><script>
document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{const f=button.dataset.filter;document.querySelectorAll('.card').forEach(card=>card.classList.toggle('hidden',f!=='all'&&card.dataset.status!==f));}));
</script></body></html>"""
    output.write_text(document, encoding="utf-8")
    print(json.dumps({"output": str(output), "assets": len(cards)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
