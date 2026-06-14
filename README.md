# Content Studio

Content Studio is a team-shareable Codex plugin for content creation and post-production workflows.

It bundles skills for image generation, illustration prompts, Doubao TTS, Doubao AI Music, Seedance video generation, Xiaohongshu card rendering, short-video packaging, and English learning content planning.

It does not include real API keys, cookies, account publishing automation, or generated media outputs.

## Install Locally

Clone this repository, then add the repository as a local Codex plugin marketplace:

```bash
codex plugin marketplace add /path/to/content-studio
```

Then install **Content Studio** from the Codex app plugin UI. Some future CLI builds may support a direct `codex plugin add content-studio@content-studio-local` style command, but the current verified CLI path is marketplace registration plus app installation.

Start a new Codex thread after installation so the new skills are discovered.

## Included Capabilities

- Doubao / Volcengine Mandarin TTS
- Doubao / Volcengine AI Music and BGM
- Seedance / Ark premium video generation workflow
- OpenAI built-in image generation workflow notes
- Poe and Gemini image generation wrappers
- Ian Xiaohei-style illustration prompts
- Xiaohongshu card rendering only
- TikTok-style short-video packaging
- Long-video highlight planning
- English learning video workflows with external English TTS hooks

## Excluded From V1

- `elevenlabs-tts`
- Xiaohongshu account publishing
- YouTube publishing
- HeyGen account workflows
- Any real `.env`, API key, cookie, token, log, generated output, or local media file

## Configuration

Copy `.env.example` to a private location and fill in provider credentials locally. Prefer provider-specific files under `~/.config/content-studio/` or your own secret manager.

See `docs/configuration.md` and `docs/security.md`.

## Repository Layout

```text
.agents/plugins/marketplace.json
plugins/content-studio/.codex-plugin/plugin.json
plugins/content-studio/skills/
docs/
```

## Development

Run validation before sharing:

```bash
python3 <codex-skill-root>/plugin-creator/scripts/validate_plugin.py plugins/content-studio
rg -n -i "api[_-]?key|secret|token|cookie|authorization|bearer|password|<personal-absolute-path>|sso[_-]access[_-]token" .
find . -type f -size +20M -print
```

The sensitive scan should only show placeholder configuration or security documentation.
