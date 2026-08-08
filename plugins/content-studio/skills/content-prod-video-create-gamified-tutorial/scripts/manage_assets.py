#!/usr/bin/env python3
"""Manage the bundled gamified-tutorial starter pack."""

from __future__ import annotations

import sys
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

from asset_pack import run_cli  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(run_cli(Path(__file__).resolve().parents[1] / "assets" / "starter-pack"))
