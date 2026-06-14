#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
PYTHON_BIN="$CODEX_HOME_DIR/skill-runtimes/xhs-note-creator/.venv/bin/python"

if [ ! -x "$PYTHON_BIN" ]; then
  echo "xhs-note-creator runtime is missing: $PYTHON_BIN" >&2
  echo "Run: python3 -m venv \"$CODEX_HOME_DIR/skill-runtimes/xhs-note-creator/.venv\" && \"$PYTHON_BIN\" -m pip install -r \"$SKILL_DIR/requirements.txt\"" >&2
  exit 1
fi

cd "$SKILL_DIR"
exec "$PYTHON_BIN" scripts/render_xhs.py "$@"
