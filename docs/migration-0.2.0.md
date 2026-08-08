# Migration to 0.2.0

The repository is now the only editing source. Existing `~/.agents/skills/content-*` copies are legacy installation sources and can be archived after plugin canary validation.

## Direct Successors

| Legacy Skill | 0.2.0 Skill |
| --- | --- |
| `image-styles` | `content-asset-img-imagegen-style-library` |
| `video-highlight-skill` | `content-asset-video-video-highlight-skill` |
| `ian-xiaohei-illustrations` | `content-prod-img-imagegen-ian-xiaohei-illustrations` |
| `doubao-music-generation` | `content-prod-music-doubao-music-generation` |
| `doubao-tts-generation` | `content-prod-voice-doubao-tts-generation` |
| `seedance-video-generation` | `content-prod-video-generate-seedance-shot` |
| `xhs-note-creator` renderer capability | `content-prod-img-html-css-social-card-renderer` |
| `tiktok-video-generator` | `content-prod-video-compose-remotion-video` |
| plugin `imagegen` copy | Codex built-in image generation |
| `content-idea-topic-discovery` | `content-idea-ai-news-radar` |
| `content-asset-search-media-assets` | `content-asset-licensed-media-finder` |

The old Topic Discovery name was removed after its contract became explicitly AI-news focused. The generic Search Media Assets name was replaced by Licensed Media Finder to make the licensing contract explicit. Use `content-idea-china-social-radar` for bounded Chinese social search and `content-idea-ai-news-radar` for cross-source AI-news verification and ranking. No old-name aliases are shipped.

The former broad `content-prod-video-high-quality-ai-short-video` orchestrator was removed after casebook review because it duplicated preproduction, composition, and QA responsibilities already owned by the concrete video Skills. No legacy aliases are shipped.

## Removed Without a Stable Successor

The old Gemini and Poe wrappers, English Word Theater, and Real World English workflows are not part of `0.2.0`. Reintroduce a capability only as a new public `content-*` Skill with a safe, testable runtime contract.

## Rollback

Disable the plugin, restore the dated Skill archive outside the plugin cache, and start a new Codex task. The canary archive should include each source name, hash, and migration destination.
