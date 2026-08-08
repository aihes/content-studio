"""Resolve the bundled or user-supplied Agent Workshop asset library."""

from __future__ import annotations

import os
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_LIBRARY = SKILL_ROOT / "assets" / "agent-workshop"


def resolve_library(explicit: Path | None = None) -> Path:
    if explicit is not None:
        library = explicit.expanduser().resolve()
    elif os.environ.get("CONTENT_STUDIO_ASSET_LIBRARY"):
        library = Path(os.environ["CONTENT_STUDIO_ASSET_LIBRARY"]).expanduser().resolve()
    else:
        library = BUNDLED_LIBRARY.resolve()
    if not (library / "asset-manifest.json").is_file():
        raise FileNotFoundError(f"Agent Workshop asset manifest not found: {library / 'asset-manifest.json'}")
    return library
