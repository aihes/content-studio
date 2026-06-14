# Configuration

Content Studio never ships real credentials. Each team member must configure provider credentials locally.

## Recommended Secret Locations

Use one of these approaches:

- private shell environment variables;
- provider-specific env files under `~/.config/content-studio/`;
- a team-approved secret manager.

Do not commit `.env`, cookies, tokens, generated outputs, or logs.

## Providers

### Doubao / Volcengine TTS

Used by `doubao-tts-generation`.

Required values depend on the selected API route:

- `VOLC_TTS_API_VERSION`
- `VOLC_TTS_APPID`
- `VOLC_TTS_ACCESS_TOKEN`
- `VOLC_TTS_API_KEY`
- `VOLC_TTS_RESOURCE_ID`
- `VOLC_TTS_MODEL`
- `VOLC_TTS_VOICE`

The default Chinese social-video voice is documented as `zh_female_xiaohe_uranus_bigtts`.

### Doubao / Volcengine AI Music

Used by `doubao-music-generation`.

- `VOLCENGINE_AI_MUSIC_ACCESS_KEY_ID`
- `VOLCENGINE_AI_MUSIC_SECRET_ACCESS_KEY`
- `VOLCENGINE_AI_MUSIC_REGION`

### Seedance / Ark

Used by `seedance-video-generation`.

- `ARK_API_KEY`
- `SEEDANCE_ENDPOINT`
- `SEEDANCE_MODEL`

Seedance should be reserved for premium video generation. Routine social content should prefer cheaper local composition workflows.

### Image Providers

Optional providers:

- `OPENAI_API_KEY`
- `POE_API_KEY`
- `GEMINI_API_KEY`

Prefer built-in image generation when available before using API-key based fallbacks.

### English TTS

This plugin does not bundle `elevenlabs-tts`.

English learning video skills can call a separately installed English TTS provider. If no provider is available, generate scripts and subtitle assets first, then add voiceover in a later step.
