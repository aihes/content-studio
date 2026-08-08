# Content Studio

[English](README.md) | [简体中文](README_CN.md)

Content Studio is a public Codex plugin containing 21 source-backed content research and production Skills. The repository is the canonical source; installed Skill folders are build or installation outputs, not editing locations.

Version `0.3.1` targets macOS and adds an explicit Linux/Multica server handoff target. It intentionally excludes account publishing, internal operations, personal voice clones, personal characters, credentials, private data sources, logs, and generated media.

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
plugins/content-studio/bin/content-studio doctor --json --skill content-prod-img-html-css-social-card-renderer
```

Install a versioned runtime only through an explicit command:

```bash
plugins/content-studio/bin/content-studio setup --profile minimal
plugins/content-studio/bin/content-studio setup --profile media
```

The runtime is stored under `~/.local/share/content-studio/0.3.1`. Setup never invokes Homebrew or `sudo`.
The `media` and `all` profiles install the SHA-256-verified `yt-dlp` version pinned in `plugins/content-studio/runtime/tools.lock.json`. YouTube commands use `content-studio tool yt-dlp -- ...`, and bundled X scripts receive the same isolated tool first on `PATH`.

For a controlled Linux/Multica host, use the explicit server target. It reuses
system Chromium and existing media tools, skips browser download, and reports
each public Skill as `native`, `host-connector`, or `render-handoff`:

```bash
CONTENT_STUDIO_RUNTIME_HOME=/opt/content-studio/runtime/0.3.1 \
CONTENT_STUDIO_CHROMIUM_PATH=/usr/bin/chromium-browser \
plugins/content-studio/bin/content-studio setup --profile server
plugins/content-studio/bin/content-studio doctor --json --target multica-server
```

The separate `deploy/multica/skills/content-studio-server` deployment Skill is
not part of the public 21-Skill plugin. It routes restricted host jobs and builds
Mac render handoff packages without exposing Provider credentials to an Agent.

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
│   ├── content-asset-img-imagegen-style-library — Codex ImageGen style and prompt reference library
│   ├── content-asset-licensed-media-finder — licensed image, video, audio, and GIF discovery
│   ├── content-asset-video-video-highlight-skill — long-video indexing, clip plans, highlights, and recap pages
│   ├── content-asset-x-toolkit — read-only public X research and media capture
│   └── content-asset-youtube-toolkit — YouTube search, metadata, authorized downloads, clips, and subtitles
├── ideas (3) — find current signals, verify news, and decide how to frame it
│   ├── content-idea-ai-news-radar — four-line AI-news verification, ranking, and daily infographic
│   ├── content-idea-china-social-radar — bounded Chinese social search with explicit paid fallback
│   └── content-idea-living-minds-council — source-grounded council of living thinkers for decisions
└── production (13) — turn research and ideas into publishable deliverables
    ├── writing (1)
    │   └── content-prod-blog-content-creator — evidence-backed blogs, tutorials, and analysis
    ├── images (2)
    │   ├── content-prod-img-imagegen-ian-xiaohei-illustrations — Xiaohei/Ian article illustrations generated with Codex ImageGen
    │   └── content-prod-img-html-css-social-card-renderer — deterministic HTML/CSS social cards rendered with Playwright
    ├── 3d (1)
    │   └── content-prod-model3d-seed3d-model-generation — image-to-PBR 3D generation and validation
    ├── audio (2)
    │   ├── content-prod-music-doubao-music-generation — songs, background music, and audio mixing
    │   └── content-prod-voice-doubao-tts-generation — Mandarin narration, mastering, and video mix-in
    └── video (7)
        ├── engines and providers (2)
        │   ├── content-prod-video-compose-remotion-video — deterministic final composition with Remotion, Lottie, audio, and captions
        │   └── content-prod-video-generate-seedance-shot — paid text/image-to-video shot generation and verification
        ├── complete visual formats (3)
        │   ├── content-prod-video-create-gamified-tutorial — asset-backed game-like teaching with levels and progression
        │   ├── content-prod-video-create-retro-pixel-explainer — bundled-sprite retro-pixel explainer videos
        │   └── content-prod-video-create-whiteboard-explainer — narrated whiteboard explainers with synchronized hand reveals
        └── reusable components (2)
            ├── content-prod-video-add-robot-presenter-overlay — circular robot presenter with lip-sync cues
            └── content-prod-video-create-shape-morph-effect — closed-shape morph effect for larger compositions
```

Choose `content-asset-*` when you need inputs, `content-idea-*` when you need a topic or decision frame, and `content-prod-*` when you need a finished artifact. For video, `content-prod-video-compose-remotion-video` is the general compositor, while the other video Skills provide specialized formats or generation paths.

The current breaking-name mapping is in [docs/migration-0.3.0.md](docs/migration-0.3.0.md). Earlier prototype migrations remain in [docs/migration-0.2.0.md](docs/migration-0.2.0.md).

## 20-Skill Casebook

The self-demo casebook records the 20 public Skills present in the completed 2026-08-08 reference run against one shared topic: “How one plugin goes from topic discovery to a finished video.” The later `content-idea-china-social-radar` addition has its own dry-run and bounded live smoke contract and is not retroactively presented as part of that historical run. The committed summary contains the terminal status of those 20 cases plus small WebP previews; full local inputs, commands, media, hashes, Provider attempt counts, QA, and the filterable HTML report remain under the Git-ignored workspace output directory.

- [Casebook summary and previews](docs/cases/content-studio-self-demo/README.md)
- Full local report after running the casebook: `outputs/content-studio/casebook/content-studio-self-demo-20260808/report/index.html`
- Full local results: `outputs/content-studio/casebook/content-studio-self-demo-20260808/manifest.json`

The 2026-08-08 reference run now retains 20 terminal `pass` results after removing the redundant broad video orchestrator. Paid providers were submitted at most once each; no account was logged in and nothing was published.

## Configuration and Outputs

Provider configuration lives under `~/.config/content-studio/`. Precedence is command-line argument, process environment, explicitly selected env file, repository `.env`, provider config, shared user `.env`, then public default. No public default contains a personal identity, private source, or custom voice identifier.

For one persistent user-level file shared by globally installed copies, copy `.env.example` to `~/.config/content-studio/.env` and set mode `600`. A repository-root `.env` is also supported for local source development and is Git-ignored. The runner filters managed variables by Skill, so an asset script is not given TTS, music, Seedance, or Seed3D credentials.

Licensed-media keys belong in `media-assets.env`. Read-only social-research keys belong in `social-research.env`. X single-post capture runs `yt-dlp`, uses `TWITTERAPI_IO_API_KEY` when configured, and falls back to the external `browser-kitesurf` Skill when earlier layers return no text. `TIKHUB_API_KEY` is reserved for explicitly authorized, bounded Chinese-social search. `SCRAPECREATORS_API_KEY` remains a compatibility name for host-side research workflows. Optional headless web search can use one of `BRAVE_API_KEY`, `EXA_API_KEY`, `SERPER_API_KEY`, or `PARALLEL_API_KEY`. These variables never grant account-publishing permission, and the plugin does not call TikHub merely because a key exists.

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
