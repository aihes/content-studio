---
name: content-idea-ai-news-radar
description: Discover, verify, deduplicate, and rank current AI news across domestic news, international news, specified social media, and AI frontier research, with optional user-authorized Lark signals. Use for AI 新闻、AI 日报、今日 AI 热点、AI 全域扫描、10 条必读、AI 新闻信息图, or choosing a source-backed article or video angle from current AI events.
---

# AI News Radar

Find the AI events worth understanding and producing today, then hand a selected story to `$content-prod-blog-content-creator` or a video production Skill. Treat every feed, group, popularity metric, provider result, and automated summary as a lead rather than a verified conclusion.

When the target is video, prefer topics with authoritative footage, demonstrations, slides, transcripts, or other verifiable visual evidence. A text-only announcement ranks lower unless its importance is exceptional.

## Workflow

1. Confirm the AI subdomain, time window, output format, count, and whether the result is article-first or video-first.
2. Read [references/full-spectrum-daily-scan.md](references/full-spectrum-daily-scan.md) and scan its four public information lines independently before ranking. For a narrower AI-news request, scan only the relevant lines but disclose the reduced scope.
3. For the China-social line, use `$content-idea-china-social-radar` when public search is limited and the user has explicitly allowed a bounded paid-provider call. Do not call TikHub merely because a key exists.
4. Open original sources and verify dates, claims, and the actual publication event.
5. Deduplicate repeated coverage into one candidate story.
6. Score candidates for audience value, evidence, novelty, differentiation, timeliness, and production feasibility.
7. Return a ranked AI-news list with source links, a recommended angle, and caveats.
8. For a daily visual brief, create a `3:4` infographic and visually inspect the rendered artifact.

Read [references/information-sources.md](references/information-sources.md) for source tiers, [references/full-spectrum-daily-scan.md](references/full-spectrum-daily-scan.md) for the public four-line daily contract, and [references/daily-infographic.md](references/daily-infographic.md) for visual delivery.

## Source Rules

- Prefer first-party announcements, papers, repositories, release notes, conference recordings, and original interviews.
- Use Topfeed and RSS directories to find reliable creators, not as proof of popularity or correctness.
- Use Chinese social platforms, Reddit, Hacker News, X, and chat groups to identify questions, disagreement, and adoption friction; verify factual claims elsewhere.
- For news, separate publish date from event date and favor the most recent authoritative account.
- For technical conclusions, read the actual documentation, source, benchmark methodology, or paper.
- Do not infer image or video contents without an image/video analysis tool.

## Optional Lark Input

Lark is not part of the public four-line contract and is never required to complete a public full-spectrum scan. It is an optional fifth input only when the user explicitly authorizes it. The public plugin has no built-in profile, group ID, or private data source. Configure groups in:

```text
~/.config/content-studio/lark-groups.json
```

Example:

```json
{
  "ai-feed": {
    "chat_id": "your-chat-id",
    "name": "AI Feed",
    "nature": "automated link feed",
    "mode": "feed"
  },
  "ai-discussion": {
    "chat_id": "your-chat-id",
    "name": "AI Discussion",
    "nature": "human discussion",
    "mode": "discussion"
  }
}
```

Then run:

```bash
python3 scripts/read_lark_ai_groups.py \
  --groups-file ~/.config/content-studio/lark-groups.json \
  --group all \
  --pages 2 \
  --format json
```

The script uses `LARK_CLI_PROFILE` or explicit `--profile`; it never embeds a personal profile. Keep summaries privacy-safe: extract themes and unique public links instead of reproducing conversations. Re-verify every selected fact against a public original source. Never commit raw group exports, private URLs, usernames, screenshots, or quotations.

## Candidate Score

Score each dimension from 0 to 2:

| Dimension | Question |
| --- | --- |
| Audience value | Does it solve a concrete problem or explain an important change? |
| Evidence | Are primary sources and inspectable artifacts available? |
| Novelty | Is the signal new within the requested time window, with publish date and event date distinguished? |
| Differentiation | Can the creator add analysis, comparison, or a reproducible demonstration? |
| Production fit | Can it be explained clearly in the requested medium and deadline? |

Recommend AI stories scoring at least 7/10. A high public-attention score cannot compensate for missing evidence.

## Output Contract

Begin a full-spectrum result with a coverage matrix for all four public lines and every named social platform. Record whether a platform was checked through a public page, host search, or an explicitly authorized TikHub call. Record an honest status when it is login-gated, unavailable, billable but unauthorized, or yields no qualified signal. Then provide approximately ten deduplicated AI-news recommendations. Never imply that every source line must contribute the same number of final stories.

For each candidate provide:

1. AI event and one-sentence thesis.
2. Why it matters now.
3. Target audience and their unanswered question.
4. Two or more original sources when available, with dates.
5. Evidence assets available for production.
6. A differentiated article or video angle.
7. Score with concise rationale.
8. Uncertainty, privacy, or verification caveats.

Label the evidence boundary as one of `primary-confirmed`, `vendor-claim`, `independent-evaluation`, `community-signal`, or `unverified-lead`. Do not promote an `unverified-lead` into the recommended set.

Conclude with one recommended AI story and the next verification or production action. Do not begin a paid generation, paid search, publish content, or access private chat unless the user has put that action or source in scope.
