# Full-Spectrum Daily AI Scan

Use this contract for `全域热点`, `AI 全域扫描`, `每日 AI 新闻`, or another request that explicitly asks for broad daily discovery. The public workflow has four independent information lines:

1. 国内热点
2. 国外热点
3. 指定社交媒体
4. AI 前沿

Do not replace one line with another because one is easier to search. Complete a coverage ledger before selecting topics. The default window is the most recent 24 hours in the user's timezone. When a line has too little qualified material, expand to seven days and disclose the fallback on every affected item.

## Line 1: 国内热点

Scan public mainland-China sources:

- official company and research-lab announcements;
- government, regulator, university, and conference sites;
- reputable AI and technology publications;
- product releases, policy changes, funding or industry events with a checkable original source.

Prefer the original Chinese announcement over a rewritten article. Separate announcement date, event date, and scheduled future date. Treat launch specifications and benchmark results as vendor claims until independently verified.

## Line 2: 国外热点

Scan a mix of:

- Topfeed creator feeds and their original articles;
- OpenAI, Anthropic, Google DeepMind, Meta AI, Microsoft, NVIDIA, Hugging Face, and other relevant official sources;
- authoritative newsrooms and engineering blogs;
- Hacker News, Reddit, YouTube, GitHub Trending, and public X posts as discovery or adoption signals.

Topfeed is a discovery surface, not final evidence. For every Topfeed lead record the feed name, original article title, original publication date, and original article URL. Open the original before ranking it.

## Line 3: 指定社交媒体

Check each named platform separately. The default public matrix is:

- Bilibili
- Douyin
- Xiaohongshu
- WeChat Search and Channels
- WeChat Official Accounts
- Weibo
- Kuaishou
- Zhihu
- Tencent Video
- YouTube
- Reddit
- Hacker News
- X

For each platform record one status:

- `verified-public`: a dated public item and its visible signal were verified;
- `verified-provider`: a bounded provider search returned normalized public metadata;
- `public-limited`: a public surface loaded, but indexing or metadata was incomplete;
- `login-required`: useful search or metadata required authentication;
- `paid-fallback-not-authorized`: a paid fallback existed but was not explicitly authorized;
- `unavailable`: the surface could not be reached or rendered reliably;
- `no-qualified-signal`: the surface was checked, but nothing met the date and evidence bar.

For a retained item capture title, account or publisher, publication date, canonical public URL, and visible interaction count when available. Never fabricate a zero interaction count when the platform hides it. A social post is a community or distribution signal unless it is the original announcement itself; verify technical and business claims elsewhere.

Use `$content-idea-china-social-radar` for a bounded China-social search when public Web coverage is insufficient and the user explicitly authorizes paid-provider use. Keep its provenance as `tikhub`, use one platform and one page by default, and never promote its results above `community-signal` without opening a primary source. If paid use is not authorized, record `paid-fallback-not-authorized` as a limitation rather than calling the provider.

Do not log in, use cookies, bypass access controls, or publish content unless the user separately authorizes that action and an appropriate private capability is in scope.

## Line 4: AI 前沿

Scan official lab publications, new papers, benchmarks, repositories, and relevant conference material. For each candidate distinguish:

- vendor self-evaluation;
- independent evaluation;
- community attention;
- promised future availability;
- released code, weights, data, or reproducible artifacts that are actually available now.

For papers record version date and review status. A preprint is not peer-reviewed by default. For benchmarks read the task definition, sample size, comparison setup, and limitations instead of repeating the headline result.

## Coverage Ledger

Complete this before ranking:

| Line | Source or platform | Status | Window checked | Qualified lead | Limitation |
| --- | --- | --- | --- | --- | --- |
| domestic | official source | verified-public | 24h or disclosed fallback | URL or none | concise note |

An inaccessible platform is a coverage result, not a reason to silently omit the line. Report honest limitations in the final answer.

## Evidence Ledger

For every retained lead record:

- canonical original URL;
- publisher or account;
- original title;
- publish date and event date when different;
- key factual claim and exact number;
- discovery source or line;
- corroborating source when available;
- evidence boundary;
- reusable visual, demo, paper, repository, or transcript;
- uncertainty and access limitations.

Use these evidence labels:

- `primary-confirmed`: directly supported by a dated original artifact;
- `vendor-claim`: supported only by the company or product owner;
- `independent-evaluation`: supported by an inspectable independent method;
- `community-signal`: discussion, votes, stars, reposts, or creator attention;
- `unverified-lead`: plausible but not sufficiently supported.

Do not recommend an `unverified-lead`. A story may carry more than one label when facts have different boundaries.

## Cross-Validation and Selection

1. Merge rewrites and social echoes into the original event.
2. Cross-check important claims against a second independent source when one exists.
3. Preserve disagreement instead of averaging it away.
4. Score the deduplicated candidates using the main Skill rubric.
5. Select approximately ten recommendations; quality takes precedence over filling a quota.
6. Balance the final list by significance, not by forced equality between source lines.

For each recommendation include:

1. what happened;
2. why it matters now;
3. evidence boundary and what remains unverified;
4. source links and dates;
5. a differentiated article angle;
6. a differentiated video angle.

## Private Inputs Stay Separate

Lark, private workspaces, account-only feeds, and user-specific connectors are outside this public four-line contract. If a user explicitly supplies an authorized private source, treat it as an optional fifth discovery input. Export only privacy-safe themes and public URLs, then verify selected facts publicly. Never embed personal profiles, group IDs, member names, messages, screenshots, or private links in a public Skill or tracked artifact.
