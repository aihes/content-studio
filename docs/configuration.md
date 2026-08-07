# Configuration

Content Studio ships no credentials. Provider files live under `~/.config/content-studio/` and should be mode `600`.

| Provider or source | Default file |
| --- | --- |
| Volcengine TTS | `volcengine-tts.env` |
| Volcengine AI Music | `volcengine-ai-music.env` |
| Ark Seedance | `seedance.env` |
| ShengSuanYun Seed3D | `shengsuanyun.env` |
| Optional Lark topic sources | `lark-groups.json` |

The fixed precedence is:

1. Explicit command-line argument.
2. Process environment variable.
3. Provider-specific config file.
4. Public default.

Public defaults contain no personal identity, cloned voice, private source, or machine-specific path. Custom voices and private groups stay in local ignored configuration.

Use `plugins/content-studio/bin/content-studio doctor --json` to check only whether expected config files exist; doctor never reads or prints their values.

Outputs belong to the current workspace. Pass `--output` or `--output-dir`; when using the shared runner, the default is `outputs/content-studio/<skill>`.
