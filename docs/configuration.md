# Configuration

Content Studio ships no credentials. Provider files live under `~/.config/content-studio/` and should be mode `600`.

| Provider or source | Default file |
| --- | --- |
| Licensed media search | `media-assets.env` |
| Public social research | `social-research.env` |
| Volcengine TTS | `volcengine-tts.env` |
| Volcengine AI Music | `volcengine-ai-music.env` |
| Ark Seedance | `seedance.env` |
| ShengSuanYun Seed3D | `shengsuanyun.env` |
| Optional Lark topic sources | `lark-groups.json` |

## Public research providers

The public configuration contract keeps research credentials separate from account publishing:

| Provider | Variables | Read-only use |
| --- | --- | --- |
| TwitterAPI.io | `TWITTERAPI_IO_API_KEY`, optional `TWITTERAPI_IO_BASE_URL` | One-post X capture and bounded X search. |
| TikHub | `TIKHUB_API_KEY`, optional `TIKHUB_BASE_URL` | Capture public Xiaohongshu, Bilibili, Zhihu, WeChat Official Account, and YouTube URLs. |
| ScrapeCreators | `SCRAPECREATORS_API_KEY` | Cross-platform recent-content search for X, TikTok, Instagram, Threads, Pinterest, and LinkedIn in compatible research workflows. |
| Web search backends | one of `BRAVE_API_KEY`, `EXA_API_KEY`, `SERPER_API_KEY`, `PARALLEL_API_KEY` | Optional headless web discovery when the agent has no built-in web search. |
| Apify | `APIFY_API_TOKEN` | Compatibility fallback for older social crawlers; prefer ScrapeCreators. |

Put these variables in `~/.config/content-studio/social-research.env`. They are provider credentials for public, read-only research only. They do not authorize posting, replying, liking, following, account administration, private-content access, CAPTCHA bypass, or broad unbounded crawling.

The `content-asset-x-toolkit` bundled media downloader still uses `yt-dlp` and only reads a browser session after explicit user authorization. Setting `TWITTERAPI_IO_API_KEY` does not cause the downloader to read cookies or publish anything. TwitterAPI.io, TikHub, and ScrapeCreators variables are also available as a stable compatibility contract for a host or future public read-only adapter; Content Studio `0.2.0` does not silently call paid providers merely because a key exists.

Licensed media-search variables belong in `~/.config/content-studio/media-assets.env`. See the provider matrix in `plugins/content-studio/skills/content-asset-search-media-assets/references/providers.md` for supported media types and license handling.

The fixed precedence is:

1. Explicit command-line argument.
2. Process environment variable.
3. Provider-specific config file.
4. Public default.

Public defaults contain no personal identity, cloned voice, private source, or machine-specific path. Custom voices and private groups stay in local ignored configuration.

Use `plugins/content-studio/bin/content-studio doctor --json` to check only whether expected config files exist; doctor never reads or prints their values.

Outputs belong to the current workspace. Pass `--output` or `--output-dir`; when using the shared runner, the default is `outputs/content-studio/<skill>`.
