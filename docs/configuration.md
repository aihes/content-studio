# Configuration

Content Studio ships no credentials. The recommended global file is `~/.config/content-studio/.env` with mode `600`. Provider-specific files remain supported for finer separation.

| Provider or source | Default file |
| --- | --- |
| Shared user configuration | `.env` |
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
| TwitterAPI.io | `TWITTERAPI_IO_API_KEY`, optional `TWITTERAPI_IO_BASE_URL` | After the initial `yt-dlp` probe, enrich one public X post with text, author, date, and visible metrics. |
| Cloudflare Kitesurf | `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, optional `BROWSER_KITESURF_SKILL_DIR` | Final public-page fallback for X posts and X Articles when earlier layers return no usable text. |
| TikHub | `TIKHUB_API_KEY`, optional `TIKHUB_BASE_URL` | Explicit, bounded public search for Xiaohongshu, Bilibili, Douyin, WeChat, Weibo, Kuaishou, and Zhihu through `content-idea-china-social-radar`. |
| ScrapeCreators | `SCRAPECREATORS_API_KEY` | Cross-platform recent-content search for X, TikTok, Instagram, Threads, Pinterest, and LinkedIn in compatible research workflows. |
| Web search backends | one of `BRAVE_API_KEY`, `EXA_API_KEY`, `SERPER_API_KEY`, `PARALLEL_API_KEY` | Optional headless web discovery when the agent has no built-in web search. |
| Apify | `APIFY_API_TOKEN` | Compatibility fallback for older social crawlers; prefer ScrapeCreators. |
| Firecrawl | `FIRECRAWL_API_KEY` | Compatibility contract for the old host-side public web crawler. |
| Optional research backends | `PERPLEXITY_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `XAI_API_KEY`, `GOOGLE_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_GENAI_API_KEY`, `GROQ_API_KEY` | Legacy Last30Days reasoning/search providers; not called by current public Skills. |

Put these variables in `~/.config/content-studio/social-research.env`. They are provider credentials for public, read-only research only. They do not authorize posting, replying, liking, following, account administration, private-content access, CAPTCHA bypass, or broad unbounded crawling.

`content-asset-x-toolkit` uses a fixed single-URL route: `yt-dlp`, then one TwitterAPI.io lookup when its Key is configured, then the external `browser-kitesurf` public `content` action only when no usable text exists. The media downloader reads a browser session only after explicit user authorization. Neither path publishes, interacts, or sends X cookies to Kitesurf. TikHub is passed only to `content-idea-china-social-radar`; a live call additionally requires `--allow-paid`. ScrapeCreators remains a compatibility name for host-side workflows.

Public configuration deliberately excludes account-publishing secrets, browser cookies, private KnowFlow operations, Notion/private-source tokens, internal ElevenLabs gateways, private Volcengine VOD libraries, and OSS account credentials. Those belong to the future private extension or the external Skill that owns them.

Licensed media-search variables belong in `~/.config/content-studio/media-assets.env`. See the provider matrix in `plugins/content-studio/skills/content-asset-licensed-media-finder/references/providers.md` for supported media types and license handling.

The fixed precedence is:

1. Explicit command-line argument.
2. Process environment variable.
3. File named by `CONTENT_STUDIO_ENV_FILE`.
4. Repository-root `.env` for local source development.
5. Provider-specific config file.
6. Shared user file `~/.config/content-studio/.env`.
7. Public default.

The shared runner injects only the allowlisted variables for the selected Skill. TwitterAPI.io and Cloudflare Kitesurf variables are passed only to `content-asset-x-toolkit`; TikHub variables are passed only to `content-idea-china-social-radar`; ScrapeCreators is not passed to current public scripts. Direct execution of a Skill script bypasses this shared loader; use `plugins/content-studio/bin/content-studio run` when relying on the unified `.env`.

Public defaults contain no personal identity, cloned voice, private source, or machine-specific path. Custom voices and private groups stay in local ignored configuration.

Use `plugins/content-studio/bin/content-studio doctor --json` to check only whether expected config files exist; doctor never reads or prints their values. For the X and YouTube Skills, Doctor also requires the isolated `yt-dlp` installed by `setup --profile media` and verifies its minimum locked version.

Outputs belong to the current workspace. Pass `--output` or `--output-dir`; when using the shared runner, the default is `outputs/content-studio/<skill>`.
