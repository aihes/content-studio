# Asset Sourcing

## Asset Libraries

Set `CONTENT_STUDIO_ASSET_LIBRARY` to a user-owned local or remote asset atlas when one is available. The public plugin does not bundle a personal library path or redistribute third-party source packs.

Do not copy the full asset library into this skill. Record each selected file in `asset-manifest.json` with source URL or canonical path, creator, license, local path, and intended scene.

## Sourcing Order

1. Reuse a compatible local licensed asset.
2. Search reputable asset stores or original creator pages.
3. Adapt the asset within its license.
4. Generate only missing characters, props, or transitions with AI.

Prefer CC0, CC BY, purchased commercial licenses, or assets with explicit project permission. Do not redistribute source packs when the license permits use but not redistribution. Keep attribution where required.

## Manifest Minimum

Each production asset must contain:

```json
{
  "id": "hero-knight",
  "type": "character",
  "source": "canonical path or URL",
  "creator": "creator name",
  "license": "CC0",
  "local_path": "assets/characters/hero.png",
  "usage": "protagonist in concept 1",
  "redistribution_allowed": true
}
```
