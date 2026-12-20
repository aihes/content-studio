# X Provider Routing

Read this before changing the single-post fallback order or enabling credentials.

## Fixed order

1. Run `yt-dlp` once with `--skip-download`, a bounded socket timeout, and zero retries.
2. If `TWITTERAPI_IO_API_KEY` exists and the URL contains a numeric status ID, call the configured single-post API once.
3. If no usable post text exists, use the installed `browser-kitesurf` helper once for token verification and once for the `content` Quick Action.

Do not call Kitesurf after a prior layer has already returned usable text. Do not treat successful media metadata as proof that the complete post body was captured.

## TwitterAPI.io-compatible lookup

The original service has shut down (HTTP 410). To migrate, change both the
HTTPS base URL and key together. Use a key issued by that host. Keep any
existing custom URL if it already works. Use `--no-twitterapi` to skip this
step without changing the other providers. Redirects and responses that
omit the requested ID count as failed attempts.

- Endpoint: `GET <TWITTERAPI_IO_BASE_URL>/twitter/tweets?tweet_ids=<ID>`.
- Authentication: `X-API-Key` from `TWITTERAPI_IO_API_KEY`.
- Default base URL: `https://api.twitterapi.io`.
- Scope: one public post per invocation, zero retries.
- Output: normalize only tweet ID/URL, text, author, creation time, language, and visible interaction counters.
- Never save the complete response, header, cursor, profile payload, or signed media URL.

The Provider may bill configured requests. A present Key authorizes this bounded read-only lookup; `--no-twitterapi` is the explicit per-call override.

## Cloudflare Kitesurf

Use the external `browser-kitesurf` Skill instead of copying its API implementation into Content Studio. Discover it in this order:

1. explicit `--kitesurf-script`;
2. `BROWSER_KITESURF_SKILL_DIR/scripts/kitesurf.py`;
3. standard `browser-kitesurf` locations exposed by the current Codex environment.

The helper reads `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` from the process environment or its own untracked `.env`. First run `verify`, then:

```bash
python3 scripts/kitesurf.py content PUBLIC_X_URL \
  --wait-until domcontentloaded \
  --timeout 60000
```

Parse title, Open Graph description, visible tweet/article text, public author, and `<time datetime>`. Record only normalized fields and rendered byte count. Do not return or persist the full rendered HTML.

Kitesurf is a public-page fallback, not a universal X scraper. Do not send X login cookies, private URLs, credentials, deleted content, or restricted content. Report separately when Cloudflare authorization works but X returns incomplete content.

## Failure and evidence boundary

- Keep every attempt in order with `success`, `failed`, or a precise `skipped-*` status.
- Return nonzero only when no usable text or media metadata was obtained.
- Treat interaction counts as discovery signals, not factual verification.
- Verify product, news, data, and technical claims against an original announcement, paper, repository, or official documentation.
