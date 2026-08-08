---
name: content-idea-china-social-radar
description: Search and normalize current public Chinese social-media signals from Xiaohongshu, Bilibili, Douyin, WeChat Search and Channels, Weibo, Kuaishou, and Zhihu, and assess whether a discovered public video is currently retrievable for authorized analysis. Use for 国内社媒搜索、中文平台热点、小红书/B站/抖音/视频号/微博/快手/知乎选题, date-bounded keyword research, public-video retrieval feasibility, or when public Web search is login-gated and an explicit bounded TikHub fallback is appropriate.
---

# China Social Radar

Find public Chinese social-media leads for research and content ideation. Treat every result, interaction count, hot list, and provider response as a discovery signal rather than proof of a factual claim.

## Workflow

1. Confirm the keyword, platforms, time window, sort order, result limit, and whether paid-provider use is allowed.
2. Try stable public pages or host Web search when they provide enough dated evidence.
3. If coverage is limited, run the bundled TikHub search only with explicit `--allow-paid`; use one page, zero retries, and the smallest platform set needed.
4. Deduplicate repeated posts and obvious reposts. Keep the canonical public URL, title, author, publication time, visible metrics, and platform.
5. Open promising results when possible and verify important claims against first-party announcements, papers, official documentation, or another independent source.
6. Return a platform coverage matrix plus ranked social signals. Label all uncorroborated platform results `community-signal`.

Read [references/provider-contract.md](references/provider-contract.md) before a paid call or a multi-platform scan. Read [references/video-download-capability.md](references/video-download-capability.md) before promising that a discovered video can be downloaded or sending it to a video-analysis Skill.

## Quick Start

Dry-run does not require a key and never calls TikHub:

```bash
python3 scripts/search_china_social.py \
  --platform xiaohongshu \
  --query "AI Agent" \
  --window day \
  --sort latest \
  --dry-run
```

Run one explicit paid search through the plugin runner:

```bash
content-studio run \
  content-idea-china-social-radar \
  search_china_social.py -- \
  --platform xiaohongshu \
  --query "AI Agent" \
  --window day \
  --sort latest \
  --limit 10 \
  --allow-paid
```

The runner reads `TIKHUB_API_KEY` and optional `TIKHUB_BASE_URL` from `~/.config/content-studio/social-research.env`, falling back to the shared `~/.config/content-studio/.env`. Never place the key in a command, output, Skill file, or tracked artifact.

## Supported Search Surfaces

| Platform | Provider surface | Important boundary |
| --- | --- | --- |
| `xiaohongshu` | note search | Public note metadata; result links may still require platform access |
| `bilibili` | general search | Public videos with date and interaction metadata |
| `douyin` | general App search | Provider marks the selected endpoint as less stable; use as fallback |
| `wechat` | WeChat Search | `--vertical video` covers public Channels results; also supports account/article/news |
| `weibo` | advanced search | Date-bounded public post discovery |
| `kuaishou` | comprehensive search | Public content discovery with bounded time filters |
| `zhihu` | content search | Answers, articles, and videos; use `--vertical` when needed |

Tencent Video has no bundled TikHub search route in this Skill. Record it as public-Web coverage instead of pretending it was searched through TikHub.

## Paid-Call Rules

- Require explicit user scope or `--allow-paid`; never call merely because a key exists.
- Default to one platform and one page. Do not fan out across all platforms unless requested.
- Use zero automatic retries. A timeout can still be billed.
- Do not print or save the full provider response, pagination token, signed media URL, or authorization header.
- Cache or reuse same-day results rather than repeating an identical query.
- Do not log in, use cookies, bypass a CAPTCHA, publish, like, follow, or access private content.

## Output Contract

The script emits stable JSON with:

- request scope and provider endpoint;
- `provider_calls`, retry count, elapsed time, billing notice, and known cost when documented;
- normalized public result metadata without raw Provider payloads;
- coverage limitations and `community-signal` evidence labels;
- a nonzero exit and redacted stderr JSON on failure.

For a research answer, add why each retained signal matters, what remains unverified, and the official or independent source needed next. Delegate cross-line AI-news ranking and daily infographic work to `$content-idea-ai-news-radar`.

For a video request, report `searchable`, `resolvable`, `downloaded-and-verified`, or `blocked` separately. Search metadata, a provider play URL, subtitles, or a successful HTTP response do not prove that a usable video file was downloaded.
