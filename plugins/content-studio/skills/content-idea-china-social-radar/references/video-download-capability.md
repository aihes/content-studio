# China Social Video Retrieval Capability

Read this reference before saying that a discovered public video can be downloaded for analysis. Platform behavior, provider entitlements, anti-bot rules, and media URLs drift; treat the dated canary as current evidence, not a permanent guarantee.

## Status vocabulary

- `searchable`: search returned normalized public metadata. No media file is implied.
- `resolvable`: a single-item detail call returned a usable media address. Do not persist signed URLs or keys.
- `downloaded-and-verified`: a local media file exists, has a plausible size, passes `ffprobe`, includes the expected streams, and has been visually sampled.
- `blocked`: the current public or provider path failed. Record the exact stage and do not silently retry a billable call.

Never equate a title, public page, subtitle, HTTP 200, or provider response with a downloaded video.

## Verified platform matrix

Canary environment: macOS, 2026-08-08, public content only, no login, no Cookie, no publication, `yt-dlp 2026.07.04`, TikHub OpenAPI V5.3.2.

| Platform | Search canary | Media canary | Current public-plugin decision |
| --- | --- | --- | --- |
| Bilibili | Pass: five normalized results | Pass: one anonymous public MP4 downloaded and verified | `downloaded-and-verified` for individually tested public URLs; run `-F` first and select available streams dynamically |
| Xiaohongshu | Pass: five normalized results | Blocked: detail endpoint HTTP 403; public extractor found no video formats | `blocked` unless a later single-item canary succeeds |
| Douyin | Pass: five normalized results | Blocked: detail endpoint HTTP 403; public extractor required fresh Cookies | `blocked` for anonymous public mode; never read browser Cookies implicitly |
| Kuaishou | Pass: five normalized results | Blocked: detail endpoint HTTP 403; public extractor reported unsupported URL | `blocked` unless provider entitlement or a verified public extractor changes |
| WeChat Channels | Pass: five search results | Blocked: detail endpoint HTTP 403 before media URL and decode key | `blocked`; search `export_id` is not a downloadable video |
| Weibo | Blocked: search endpoint HTTP 400 | Not attempted because no normalized public video sample existed | `blocked`; fix and revalidate search before testing media |
| Zhihu video | Zero normalized video results | Blocked: direct video and containing-answer URLs were unsupported | `blocked`; the current adapter routes `--vertical video` through article search and must be corrected first |

The only successful download in this canary was Bilibili video `BV1khMX63EjU`. Anonymous extraction downloaded separate H.264 and AAC streams and merged them into a 50,726,045-byte MP4. The 793.54-second file passed `ffprobe` with H.264 video at 1280×590 and AAC stereo audio; seven sampled frames were readable. This proves that sample only, not every Bilibili URL.

## Search-result quality gates

Before selecting a video for retrieval:

1. Require a non-empty platform item ID and title.
2. Require a public canonical page, except WeChat Channels search results may initially carry only a short-lived `export_id`.
3. Confirm the item is a video. Xiaohongshu popular results can mix image notes; Douyin and Kuaishou normalization can surface chapter or sorting objects as false results.
4. Recheck publication time. A requested `week` window can still return older high-popularity items.
5. Treat visible views, likes, comments, collections, and shares as platform signals, not comparable ground truth.
6. Select one item before any detail or media request. Do not fan out downloads over all search results.

## Retrieval procedure

1. Obtain explicit scope to save the public video for analysis and record the source page.
2. Run metadata or format inspection before downloading. Keep provider and public-extractor paths distinct.
3. For TikHub, make at most one single-item detail call with zero automatic retries. A configured key is not authorization to spend or proof that its plan can access media endpoints.
4. On HTTP 400/403, timeout, empty media, or unsupported URL, return `blocked` with the exact stage. Do not retry a potentially billed request automatically.
5. For Bilibili, use a current isolated `yt-dlp`, run `-F`, select video and audio under the requested size/resolution limit, and merge with ffmpeg. Do not hard-code the canary format IDs for another video.
6. For Douyin, do not use `--cookies-from-browser` unless the user explicitly authorizes their controlled local session. Never export or persist the Cookie database.
7. For WeChat Channels, a future authorized detail response must keep `full_url` and `decode_key` from the same response. Keep both in memory, download and decrypt immediately, and never write either value to logs or result JSON.
8. Write media only to an explicit ignored output directory. Record the public source URL, sanitized method, file path, size, SHA-256, and provider-call count.
9. Run `ffprobe`, a complete decode check when practical, and representative-frame review. Claim `downloaded-and-verified` only after all required media checks pass.
10. Hand verified local media to `$content-asset-video-video-highlight-skill` for transcript, frame, highlight, or recap analysis.

## Revalidation triggers

Repeat a one-item canary before changing a platform from `blocked` when any of these changes:

- TikHub key plan or endpoint entitlement;
- provider route or response schema;
- `yt-dlp` release;
- platform access policy or anti-bot behavior;
- Cookie authorization boundary;
- downloader or decryption implementation.

Record new evidence with the test date, public source, provider calls, retry count, downloader version, output hash, `ffprobe` result, and visual QA. Preserve failures; do not rewrite a blocked result into success without a real media file.
