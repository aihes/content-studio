# Migration to 0.3.0

Version 0.3.0 makes the video Skill IDs describe whether a capability composes a full video, generates one shot, creates a complete visual format, or adds a reusable component. It also bundles the runtime assets required by the Gamified, Retro Pixel, and Whiteboard workflows.

## Video Skill Renames

| 0.2.0 Skill | 0.3.0 Skill |
| --- | --- |
| `content-prod-video-create-robot-circle-presenter` | `content-prod-video-add-robot-presenter-overlay` |
| `content-prod-video-gamified-tutorial-video` | `content-prod-video-create-gamified-tutorial` |
| `content-prod-video-remotion-lottie-video` | `content-prod-video-compose-remotion-video` |
| `content-prod-video-retro-pixel-explainer-video` | `content-prod-video-create-retro-pixel-explainer` |
| `content-prod-video-seedance-video-generation` | `content-prod-video-generate-seedance-shot` |
| `content-prod-video-shape-morph-animation` | `content-prod-video-create-shape-morph-effect` |
| `content-prod-video-whiteboard-explainer-video` | `content-prod-video-create-whiteboard-explainer` |

No old-name aliases are shipped. Existing ignored output folders are not renamed or deleted; new runs use `outputs/content-studio/<0.3.0-skill-id>`.

## Bundled Assets

- `content-prod-video-create-gamified-tutorial` stages a verified CC0 starter pack by default. Pass `--assets none` to initialize without it, or `--asset-library` for a compatible user-owned manifest-backed replacement.
- `content-prod-video-create-retro-pixel-explainer` stages the MIT Agent Workshop production pack by default. Its scripts resolve an explicit `--asset-library`, then `CONTENT_STUDIO_ASSET_LIBRARY`, then the bundled pack.
- `content-prod-video-create-whiteboard-explainer` retains one canonical hand-marker bitmap and adds a machine-readable anchor and mirror contract.

Run `content-studio doctor --json --skill NAME` after reinstalling the plugin. The Gamified default route requires Godot; Blender remains optional.

## Local Upgrade

Reinstall `content-studio@content-studio-local`, start a new Codex task, and verify that all seven 0.3.0 names appear exactly once and none of the 0.2.0 names remain discoverable. Runtime dependencies now live under `~/.local/share/content-studio/0.3.0`.
