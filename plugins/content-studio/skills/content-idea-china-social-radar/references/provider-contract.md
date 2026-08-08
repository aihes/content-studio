# TikHub Provider Contract

TikHub is an optional paid fallback for public, read-only discovery. Content Studio does not call it automatically when a key is present.

This contract governs the bundled search adapter. It does not promise media download support. Read [video-download-capability.md](video-download-capability.md) before evaluating whether a selected public video can be retrieved.

## Bounded defaults

- one platform per invocation;
- first page only;
- default result limit 10, hard limit 20;
- zero retries;
- 30-second timeout;
- no media download, login, Cookie, or account action;
- no raw response, cursor, signed URL, or credential in output.

## Endpoint map

The bundled adapter targets the following TikHub OpenAPI 5.3.2 routes:

| Platform | Route |
| --- | --- |
| Xiaohongshu | `/api/v1/xiaohongshu/app_v2/search_notes` |
| Bilibili | `/api/v1/bilibili/web/fetch_general_search` |
| Douyin | `/api/v1/douyin/search/fetch_general_search_v2` |
| WeChat Search / Channels | `/api/v1/wechat_search/v2/fetch_search` with `raw=false` |
| Weibo | `/api/v1/weibo/web_v2/fetch_advanced_search` |
| Kuaishou | `/api/v1/kuaishou/app/search_comprehensive` |
| Zhihu | `/api/v1/zhihu/web/fetch_article_search_v3` |

TikHub documents the WeChat Search route at USD 0.01 per request. Other route prices are not hard-coded because provider pricing can change; the adapter reports `null` when the live response does not expose cost. Every successful response may still be billable.

## Evidence boundary

Provider search proves only that a public platform result was returned at a particular time. It does not prove:

- the post is correct or original;
- displayed interactions are complete or comparable across platforms;
- a company claim has independent support;
- the content remains accessible later;
- high attention equals audience value or product quality.

Keep uncorroborated results labeled `community-signal`. Promote a claim to `primary-confirmed` only after opening the original first-party artifact.

## Failure behavior

Treat authentication errors, rate limits, timeouts, provider failures, invalid JSON, and nested business errors as failures. Do not silently substitute an empty successful result. A public browser or Web-search fallback may run afterward, but its provenance must remain explicit.
