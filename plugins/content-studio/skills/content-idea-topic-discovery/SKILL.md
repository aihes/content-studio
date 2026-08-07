---
name: content-idea-topic-discovery
description: Discover and rank high-value content topics from public primary sources, creator feeds, community discussion, YouTube, and optional user-configured Lark groups. Use for 发现主题、内容选题、什么值得写、AI 日报、每日信息图, source-backed topic scans, or choosing a differentiated article or video angle.
---

# Topic Discovery

Discover topics worth producing, then hand a selected topic to `$content-prod-blog-content-creator` or a video production Skill. Treat every feed, group, popularity metric, and automated summary as a lead rather than a verified conclusion.

When the target is video, prefer topics with authoritative footage, demonstrations, slides, transcripts, or other verifiable visual evidence. A text-only announcement ranks lower unless its importance is exceptional.

## Workflow

1. Confirm the requested domain, time window, output format, count, and whether the result is article-first or video-first.
2. Scan source-discovery surfaces such as Topfeed, official feeds, community discussions, GitHub, YouTube, and optional user-configured Lark groups.
3. Open original sources and verify dates, claims, and the actual publication event.
4. Deduplicate repeated coverage into one candidate topic.
5. Score candidates for audience value, evidence, novelty, differentiation, timeliness, and production feasibility.
6. Return a ranked list with source links, a recommended angle, and caveats.
7. For a daily visual brief, create a `3:4` infographic and visually inspect the rendered artifact.

Read [references/information-sources.md](references/information-sources.md) for source tiers and [references/daily-infographic.md](references/daily-infographic.md) for visual delivery.

## Source Rules

- Prefer first-party announcements, papers, repositories, release notes, conference recordings, and original interviews.
- Use Topfeed and RSS directories to find reliable creators, not as proof of popularity or correctness.
- Use Reddit, Hacker News, X, and chat groups to identify questions, disagreement, and adoption friction; verify factual claims elsewhere.
- For news, separate publish date from event date and favor the most recent authoritative account.
- For technical conclusions, read the actual documentation, source, benchmark methodology, or paper.
- Do not infer image or video contents without an image/video analysis tool.

## Optional Lark Input

The public plugin has no built-in profile, group ID, or private data source. Configure groups in:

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

The script uses `LARK_CLI_PROFILE` or explicit `--profile`; it never embeds a personal profile. Keep summaries privacy-safe: extract themes and unique links instead of reproducing entire conversations. Never commit raw group exports.

## Candidate Score

Score each dimension from 0 to 2:

| Dimension | Question |
| --- | --- |
| Audience value | Does it solve a concrete problem or explain an important change? |
| Evidence | Are primary sources and inspectable artifacts available? |
| Novelty | Is the signal new within the requested time window? |
| Differentiation | Can the creator add analysis, comparison, or a reproducible demonstration? |
| Production fit | Can it be explained clearly in the requested medium and deadline? |

Recommend topics scoring at least 7/10. A high public-attention score cannot compensate for missing evidence.

## Output Contract

For each candidate provide:

1. Topic and one-sentence thesis.
2. Why it matters now.
3. Target audience and their unanswered question.
4. Two or more original sources when available, with dates.
5. Evidence assets available for production.
6. A differentiated article or video angle.
7. Score with concise rationale.
8. Uncertainty, privacy, or verification caveats.

Conclude with one recommended topic and the next research action. Do not begin a paid generation, publish content, or access private chat unless the user has put that source in scope.
