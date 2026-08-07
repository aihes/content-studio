# Topic Scorecard

Score each dimension from 1 to 5. A topic passes only when the total is at least 20/25 and `evidenceQuality` is at least 4.

| JSON key | Question | 1 | 3 | 5 |
| --- | --- | --- | --- | --- |
| `audienceValue` | Will the target audience change a decision or behavior? | Trivia | Useful context | Immediate decision or workflow value |
| `conflictStrength` | Is there a concrete tension, surprise, or result? | No tension | General problem | Specific, consequential conflict |
| `evidenceQuality` | Can the core claim be proved? | Repost or assertion | Several secondary signals | Primary source plus observable proof |
| `visualPotential` | Can the proof be shown clearly? | Mostly abstract talk | Diagrams possible | Real UI, experiment, footage, or artifact |
| `timeliness` | Why does this matter now? | Stale | Enduring topic | Current event plus durable lesson |

## Qualification procedure

1. Collect 20–100 candidate signals when the user asks for discovery, then deduplicate them into distinct propositions.
2. Preserve dates, source links, platform, creator or institution, and the visible asset available.
3. Prefer a specific decision or counterintuitive result over a broad trend label.
4. Use a primary source to confirm what happened. Use platform popularity only to measure attention.
5. Prefer a topic with a reproducible demonstration over one supported only by commentary.
6. Record all five scores and one sentence of evidence for each score.

## Required JSON

Store this under `qualityGates.topicScorecard`:

```json
{
  "audienceValue": 4,
  "conflictStrength": 4,
  "evidenceQuality": 4,
  "visualPotential": 4,
  "timeliness": 4,
  "total": 20
}
```

Do not enter preproduction when the threshold fails. Either refine the angle, find better evidence, or choose another topic.
