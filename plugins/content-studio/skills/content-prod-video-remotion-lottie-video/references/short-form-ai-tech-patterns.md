# AI/Tech Short-Form Explainer Patterns

Use this reference for AI, agent, API, startup, and developer-tool short-form explainers made with Remotion.

## Cut Types

- `45-60s hook cut`: default for TikTok, Shorts, 小红书, and cold-feed reach.
- `2-3min deep explainer`: use when the user requests depth, when the topic needs education, or after a hook cut exists.

For abstract topics, make both cuts only when time allows. If forced to choose, prioritize the hook cut.

## Hook Formulas

Open with a claim, not a category label.

- `Chat APIs are becoming commodity. Agent APIs are the new moat.`
- `The next AI API will not answer your question. It will do the job.`
- `The model is not the product anymore. The workflow is.`
- `Prompt wrappers are the wrong abstraction. Delegated workflows are the product.`
- `The next AI platform war is not about answers. It is about execution.`

## 60-Second Structure

1. `0-5s`: strong thesis.
2. `5-15s`: old world, one sentence.
3. `15-30s`: new world, one sentence plus diagram.
4. `30-45s`: why it matters strategically.
5. `45-60s`: builder takeaway and quotable close.

Example for managed agents:

- Old API: model answers, your app runs the loop.
- New API: agent gets goal, tools, limits, session, and events.
- Strategic reason: runtime is harder to distill than answers.
- Builder takeaway: stop building prompt wrappers; build delegated workflows.

## Deep Explainer Structure

Use 7-10 cards for a `2-3min` explanation:

1. The sharp thesis.
2. Old model.
3. New model.
4. Key components.
5. Developer value.
6. Strategic reason.
7. Product takeaway.
8. Risk or guardrail.
9. Prediction or closing line.

## Visual Pacing Checklist

- One idea per card.
- Large headline, short supporting text.
- Change visual rhythm every `8-12s`.
- Use visible transitions: arrows, progress, old-vs-new columns, node lines, zooms, or keyword reveals.
- Avoid long static paragraphs.
- Keep safe margins for platform UI overlays.

## English Voiceover

- Use `elevenlabs-tts` for publishable English narration.
- Keep `voiceover.txt` as the source of truth and keep one spoken beat per sentence.
- Generate subtitles from final voiceover audio with ASR or forced alignment.
- Correct ASR text against `voiceover.txt`, but do not estimate timestamps from character counts.
- If subtitle text is shortened or regrouped, recompute cue starts from the first spoken word.
- Spot-check first-word alignment in the opening, middle, late section, and ending.

## Subtitle Timing And Placement

- Use one or two short lines per cue.
- Render subtitles as a transparent or semi-transparent layer near the bottom safe area, above progress bars and platform UI.
- Move bottom cards, source notes, timers, avatars, or diagrams away from the subtitle layer.
- Avoid slow subtitle fade-ins; the subtitle should be fully readable at, or slightly before, the spoken phrase begins.
- Before final export, inspect representative subtitle frames from the opening, middle, late section, and ending.

## Caption Pattern

Use a short thesis plus tags:

```text
<topic> in plain English:

<sharp contrast>
<one-sentence takeaway>

<why it matters>

#AI #AIAgents #Claude #LLM #Startups #DeveloperTools #TechTok
```

Add disclosure when relevant:

```text
AI-generated voice/video used.
```

## Publishing Iteration

- Record early signals when available: views, likes, comments, completion, and retention.
- If the long cut underperforms, recut the first `5s` and make a tighter `45-60s` version.
- Do not repost the same long cut unchanged.
