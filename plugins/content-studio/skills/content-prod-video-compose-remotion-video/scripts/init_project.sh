#!/usr/bin/env bash
# 一键脚手架：把 skill 自带的最小 Remotion+Lottie 模板拷到目标目录，
# 再把 starter Lottie JSON 放进 public/。依赖安装必须显式请求。
# 用法: init_project.sh <target-dir> [--install]
set -euo pipefail

TARGET="${1:-}"
if [ -z "$TARGET" ]; then
  echo "Usage: init_project.sh <target-dir> [--no-install]" >&2
  exit 1
fi
INSTALL="${2:-}"

SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE="$SKILL_ROOT/assets/template"
LOTTIE="$SKILL_ROOT/assets/lottie"

if [ ! -d "$TEMPLATE" ]; then
  echo "Template not found at $TEMPLATE (skill corrupted?)" >&2
  exit 1
fi

mkdir -p "$TARGET"
cp -R "$TEMPLATE/." "$TARGET/"
mkdir -p "$TARGET/public" "$TARGET/out"
cp "$LOTTIE"/*.json "$TARGET/public/" 2>/dev/null || true

echo "✓ Scaffolded Remotion + Lottie project at: $TARGET"
echo ""
echo "Next steps:"
echo "  cd \"$TARGET\""
echo "  npm ci                 # 显式安装锁定的 Remotion 依赖"
echo "  npm run dev            # remotion studio 预览"
echo "  npm run render         # 渲染 out/video.mp4"
echo ""
echo "配音/生图/生视频素材：见 skill 的 references/media-sourcing.md（委派给姊妹 skill）。"

# 不做隐式安装。只有用户显式传 --install 才安装锁定依赖。
if [ "$INSTALL" = "--install" ]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "npm is required for --install" >&2
    exit 2
  fi
  echo ""
  echo "Running npm ci from the bundled lockfile (needs network)…"
  if (cd "$TARGET" && npm ci --ignore-scripts --no-fund --no-audit); then
    echo "✓ dependencies installed"
  else
    echo "Dependency installation failed" >&2
    exit 1
  fi
else
  echo ""
  echo "Skipped dependency installation. Re-run with --install or run npm ci explicitly."
fi
