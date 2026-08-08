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

## Included Skills

- Assets: image styles, media search, video highlights, X toolkit, YouTube toolkit.
- Ideas: Living Minds Council, topic discovery.
- Production: blog, Ian illustrations, social cards, Seed3D, Doubao Music, robot presenter, gamified tutorial, high-quality AI short video, Remotion/Lottie, retro pixel, Seedance, shape morph, whiteboard, Doubao TTS.

The exact names and old-to-new mapping are in [docs/migration-0.2.0.md](docs/migration-0.2.0.md).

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
python3 /path/to/plugin-creator/scripts/validate_plugin.py plugins/content-studio
```

CI performs manifest and Skill validation, syntax checks, sensitive-data and path scans, license/provenance checks, dry-run smoke tests, and a compressed-size gate below 25 MB. It does not call paid APIs, log into accounts, or publish content.
