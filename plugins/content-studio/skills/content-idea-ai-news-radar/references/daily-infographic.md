# Daily AI Infographic

Use this reference only for scheduled daily scans, heartbeat runs, or explicit AI-daily infographic requests.

## Required delivery

Produce both:

1. The ranked, evidence-backed topic report.
2. One high-density group-share infographic derived from the same verified facts.

The infographic is a compressed distribution artifact, not a second independent analysis.

## Content contract

- For a normal daily brief, use the top 4 topics by audience value, evidence quality, and visual explainability.
- For an explicit full-spectrum or `10 条必读` request, use 8-10 compact stories from the verified recommendation set. Use the title requested by the user, such as `今日 AI 新闻 / 10 条必读`, and do not display internal topic scores.
- Keep one main editorial thread that connects the stories.
- Include: date, concise stories, key figures or concrete mechanisms, one takeaway, and short source names.
- Each story should contain one headline and one sentence of evidence or implication.
- Prefer one concrete number or mechanism over general adjectives.
- Do not include long URLs, full citations, private-chat quotes, usernames, or Lark screenshots.
- Keep the full public URLs and evidence boundaries in `source-note.md`.
- If fewer than 4 stories clear the evidence bar, publish 3. Never fill the poster with rumors.

## Visual contract

- Canvas: `1080x1440`, 3:4 portrait PNG.
- Intended reading surface: mobile group chat.
- Prefer editorial information design: clear hierarchy, strong alignment, restrained color, and generous but not wasteful spacing.
- Avoid marketing-page heroes, decorative card grids, purple-blue AI gradients, illegible microtext, and repeated empty modules.
- Use at least two non-neighboring accent colors; preserve strong black/white contrast.
- Keep visible Chinese body text at roughly 20 px or larger on the 1080 px canvas.
- Avoid single-character line breaks in headlines.

## Text integrity

All Chinese text, dates, statistics, ratings, and source labels must be rendered deterministically with HTML/CSS, SVG, Canvas, or an equivalent text engine.

Do not ask an image model to render the poster copy. `imagegen` may generate only a no-text background or editorial illustration. Explicitly prohibit letters, numbers, logos, watermarks, and fake UI text in that prompt.

Recommended font stack:

```css
"PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei",
-apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif
```

## Output layout

Honor an explicit output path first. Otherwise use:

`outputs/content-studio/content-idea-ai-news-radar/daily-ai-news-poster-YYYY-MM-DD/`

Required files:

- `daily-ai-news-YYYY-MM-DD.png`
- `index.html`
- `source-note.md`
- `report.md` when the user requests the full recommendation report alongside the poster.

Optional:

- `background.png` when a generated bitmap illustration materially improves the poster.
- A smaller preview only when needed by the destination platform.

The 2026-07-30 implementation is a reusable structural reference:

`outputs/content-studio/content-idea-ai-news-radar/daily-ai-news-poster-YYYY-MM-DD/index.html`

Reuse its production pattern, not its dated copy.

## Production sequence

1. Finish source validation and freeze the ranked topic list.
2. Select the poster stories and write compressed copy from that list.
3. Create the output directory and `source-note.md`.
4. Build deterministic layout in `index.html`.
5. Optionally generate a no-text editorial background.
6. Render the poster with Playwright or system Chrome.
7. Inspect the exported PNG at original resolution.
8. Fix overflow, awkward wrapping, weak hierarchy, and source or number mismatches.
9. Verify dimensions and final file size; prefer less than 2 MB without visibly degrading text.

## Acceptance checklist

- [ ] PNG is exactly 1080x1440.
- [ ] Date matches the scan date and timezone.
- [ ] Poster stories match the ranked report.
- [ ] Every number and score matches the source-backed copy.
- [ ] No Chinese glyph corruption or generated gibberish.
- [ ] No headline ends with a stranded single character.
- [ ] No text overlaps the illustration or footer.
- [ ] The takeaway is useful and not generic.
- [ ] Sources are named on the poster and fully linked in `source-note.md`.
- [ ] No private transcript or personally identifying group content is exposed.
- [ ] Final PNG has been visually inspected before delivery.
