# Content Studio

[English](README.md) | [简体中文](README_CN.md)

Content Studio is a public Codex plugin containing 21 source-backed content research and production Skills. The repository is the canonical source; installed Skill folders are build or installation outputs, not editing locations.

Version `0.2.0` targets macOS and intentionally excludes account publishing, internal operations, personal voice clones, personal characters, credentials, private data sources, logs, and generated media.

## Install

```bash
codex plugin marketplace add /absolute/path/to/content-studio
codex plugin add content-studio@content-studio-local
```

Start a new Codex task after installation so Skill discovery refreshes.

## Runtime

No Skill installs dependencies implicitly. Inspect the machine first:

```bash
plugins/content-studio/bin/content-studio doctor --json
plugins/content-studio/bin/content-studio doctor --json --skill content-prod-img-social-card-maker
```

Install a versioned runtime only through an explicit command:

```bash
plugins/content-studio/bin/content-studio setup --profile minimal
plugins/content-studio/bin/content-studio setup --profile media
```

The runtime is stored under `~/.local/share/content-studio/0.2.0`. Setup never invokes Homebrew or `sudo`.

Run bundled scripts through the stable JSON wrapper:

```bash
plugins/content-studio/bin/content-studio run \
  content-prod-voice-doubao-tts-generation \
  synthesize-volcengine-tts.py -- \
  --text "你好" --output outputs/content-studio/voice.wav --dry-run
```

## Skill Tree

The plugin keeps all Skill directories flat under `plugins/content-studio/skills/`, as required by Codex. The tree below is the capability map: each leaf is one discoverable Skill, for a total of 21.

```text
content-studio (21 Skills)
├── assets (5) — find, evaluate, and prepare source material
│   ├── content-asset-img-image-styles — visual-style and image-prompt reference library
│   ├── content-asset-search-media-assets — licensed image, video, audio, and GIF discovery
│   ├── content-asset-video-video-highlight-skill — long-video indexing, clip plans, highlights, and recap pages
│   ├── content-asset-x-toolkit — read-only public X research and media capture
│   └── content-asset-youtube-toolkit — YouTube search, metadata, authorized downloads, clips, and subtitles
├── ideas (2) — decide what to create and how to frame it
│   ├── content-idea-living-minds-council — source-grounded council of living thinkers for decisions
│   └── content-idea-topic-discovery — multi-source topic discovery, evidence gathering, and ranking
└── production (14) — turn research and ideas into publishable deliverables
    ├── writing (1)
    │   └── content-prod-blog-content-creator — evidence-backed blogs, tutorials, and analysis
    ├── images (2)
    │   ├── content-prod-img-ian-xiaohei-illustrations — hand-drawn Xiaohei/Ian-style article illustrations
    │   └── content-prod-img-social-card-maker — social carousels and WeChat cover graphics
    ├── 3d (1)
    │   └── content-prod-model3d-seed3d-model-generation — image-to-PBR 3D generation and validation
    ├── audio (2)
    │   ├── content-prod-music-doubao-music-generation — songs, background music, and audio mixing
    │   └── content-prod-voice-doubao-tts-generation — Mandarin narration, mastering, and video mix-in
    └── video (8)
        ├── content-prod-video-create-robot-circle-presenter — circular robot presenter with lip-sync cues
        ├── content-prod-video-gamified-tutorial-video — game-like teaching with levels and progression
        ├── content-prod-video-high-quality-ai-short-video — end-to-end, source-grounded short-video workflow
        ├── content-prod-video-remotion-lottie-video — deterministic React, Remotion, and Lottie composition
        ├── content-prod-video-retro-pixel-explainer-video — retro-pixel explainer videos
        ├── content-prod-video-seedance-video-generation — text/image-to-video generation and finishing
        ├── content-prod-video-shape-morph-animation — closed-shape morph animation
        └── content-prod-video-whiteboard-explainer-video — narrated whiteboard explainers with synchronized reveals
```

Choose `content-asset-*` when you need inputs, `content-idea-*` when you need a topic or decision frame, and `content-prod-*` when you need a finished artifact. For video, `content-prod-video-high-quality-ai-short-video` is the end-to-end orchestrator, `content-prod-video-remotion-lottie-video` is the general compositor, and the other video Skills provide specialized formats or generation paths.

The old-to-new name mapping is in [docs/migration-0.2.0.md](docs/migration-0.2.0.md).

## 21-Skill Casebook

The self-demo casebook runs every public Skill once against one shared topic: “How one plugin goes from topic discovery to a finished video.” The committed summary contains the terminal status of all 21 cases plus small WebP previews; full local inputs, commands, media, hashes, Provider attempt counts, QA, and the filterable HTML report remain under the Git-ignored workspace output directory.

- [Casebook summary and previews](docs/cases/content-studio-self-demo/README.md)
- Full local report after running the casebook: `outputs/content-studio/casebook/content-studio-self-demo-20260808/report/index.html`
- Full local results: `outputs/content-studio/casebook/content-studio-self-demo-20260808/manifest.json`

The 2026-08-08 reference run reached 21 terminal `pass` results. Paid providers were submitted at most once each; no account was logged in and nothing was published.

## Configuration and Outputs

Provider configuration lives under `~/.config/content-studio/`. Precedence is command-line argument, process environment, explicitly selected env file, repository `.env`, provider config, shared user `.env`, then public default. No public default contains a personal identity, private source, or custom voice identifier.

For one persistent user-level file shared by globally installed copies, copy `.env.example` to `~/.config/content-studio/.env` and set mode `600`. A repository-root `.env` is also supported for local source development and is Git-ignored. The runner filters managed variables by Skill, so an asset script is not given TTS, music, Seedance, or Seed3D credentials.

Licensed-media keys belong in `media-assets.env`. Read-only social-research keys belong in `social-research.env`, including `TWITTERAPI_IO_API_KEY` for bounded X capture/search, `TIKHUB_API_KEY` for public Chinese-social URL capture, and `SCRAPECREATORS_API_KEY` for compatible cross-platform recent-content research. Optional headless web search can use one of `BRAVE_API_KEY`, `EXA_API_KEY`, `SERPER_API_KEY`, or `PARALLEL_API_KEY`. These variables never grant account-publishing permission, and the plugin does not silently call a paid provider merely because a key exists.

Scripts accept explicit output arguments. The shared runner exposes `CONTENT_STUDIO_OUTPUT_DIR` and defaults to `outputs/content-studio/<skill>` in the current workspace. Nothing writes into the installed plugin directory.

See [docs/configuration.md](docs/configuration.md), [docs/security.md](docs/security.md), and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Development

```bash
python3 scripts/audit_public_plugin.py
python3 scripts/smoke_test.py
python3 scripts/casebook.py validate docs/cases/content-studio-self-demo --summary-only
python3 /path/to/plugin-creator/scripts/validate_plugin.py plugins/content-studio
```

CI performs manifest and Skill validation, syntax checks, sensitive-data and path scans, license/provenance checks, dry-run smoke tests, and a compressed-size gate below 25 MB. It does not call paid APIs, log into accounts, or publish content.
