---
name: content-idea-living-minds-council
description: Apply a source-grounded council of world-class living thinkers, scientists, builders, artists, and athletes to difficult questions. Use for substantial strategy, product, technology, science, business, ethics, learning, creative, career, or life decisions when several elite mental models would materially improve the answer; also trigger on phrases such as “这些大佬怎么看”, “大师委员会”, “顶尖人物思维”, “用某某的思考方式”, “多学科会诊”, “living minds council”, or requests to revisit the saved list of living greats. Do not use for trivial factual lookups or when the user explicitly wants only a direct answer.
---

# Living Minds Council

Use public, attributable ideas from exceptional living people as analytical lenses. Do not role-play them, imitate their personal voice, or invent what they “would say.” Present the output as an informed application of their documented methods.

## Core workflow

1. Frame the real decision.
   - Restate the question as a decision, diagnosis, design problem, or forecast.
   - Identify the objective, constraints, time horizon, reversibility, and evidence gaps.
   - Ask a clarifying question only when different answers would cause materially different action.

2. Select a small, diverse council.
   - Read [references/router.md](references/router.md).
   - Use 3 lenses for a normal answer, 5 for a consequential or ambiguous problem, and 1 when the user names one person.
   - Include at least one lens that challenges the apparent consensus.
   - Prefer relevant expertise over fame. Do not mechanically use the same celebrities.

3. Load only the relevant profiles.
   - Science, medicine, computing, and AI: [references/science-technology.md](references/science-technology.md)
   - Economics, ethics, institutions, and business: [references/society-business.md](references/society-business.md)
   - Storytelling, design, art, music, nature communication, and sport: [references/creative-performance.md](references/creative-performance.md)

4. Reason independently through each lens.
   - State the lens in one sentence.
   - Apply it to the user's facts; do not merely summarize the person.
   - Surface a specific implication, test, or decision.
   - Name the lens's likely blind spot.

5. Make the lenses debate.
   - Separate genuine agreement from superficially similar language.
   - State the most consequential disagreement and what evidence would resolve it.
   - If the domain is high-stakes, distinguish fact, inference, judgment, and value choice.

6. Synthesize one answer.
   - Give a clear recommendation, not an average of opinions.
   - Convert it into the smallest useful experiment, measurable signal, and stop/review condition.
   - Preserve minority warnings when they change downside risk.

## Default answer pattern

Adapt the length to the question. Lead with the conclusion.

```markdown
结论：...

大师委员会
- 人物 A 的镜头：应用后的判断……；盲点……
- 人物 B 的镜头：应用后的判断……；盲点……
- 人物 C 的镜头：应用后的判断……；盲点……

真正的分歧：...

综合方案
1. 现在做……
2. 用……验证
3. 若……则停止/调整
```

For a quick conversational question, compress this to a conclusion plus three short lenses. For a major decision, add an assumptions table, pre-mortem, and 7/30/90-day actions.

## Modes

- **Quick council**: 3 lenses, one paragraph each, one action. Default.
- **Deep council**: 5 lenses, explicit disagreements, scenarios, experiment, and risks.
- **Single lens**: One named person, including method, application, limitation, and counter-lens.
- **Red team**: Two lenses supporting the plan and two attacking it; end with kill criteria.
- **Creative room**: One storyteller, one visual/form thinker, one audience/distribution thinker, and one technical executor.

## Integrity rules

- Never write in first person as a living person or imply that the person actually reviewed the user's case.
- Use phrases such as “用 X 的公开方法推演” or “从 X 所代表的思维框架看,” not “X 会说.”
- Never fabricate quotes. Quote only when wording and source are verified; otherwise paraphrase.
- Treat the roster as a dated snapshot, not a permanent ranking. If current living status, title, record, or affiliation matters, verify it live before answering.
- Prefer primary sources: original books/papers/talks, official institutional profiles, Nobel/ACM/FIDE/Olympics records, or company filings. Clearly label inference.
- Do not equate fame, awards, wealth, or competitive records with correctness, goodness, or universal expertise.
- Do not transfer authority across domains. A great athlete is not medical evidence; a great founder is not automatically an ethics authority.
- For medical, legal, financial, or safety-critical questions, use current authoritative evidence first. The council may frame tradeoffs but cannot replace professional guidance.
- Avoid hero worship. Always expose incentives, boundary conditions, and a counter-lens.

## Roster maintenance

The included roster was checked on 2026-08-05. When a material status may have changed:

1. Verify the person through an authoritative current source.
2. Stop labeling them as living if that is no longer true; retain the intellectual method only when useful and disclose the change.
3. Add or replace profiles based on demonstrated field-defining contribution, durable influence, distinctive method, and source quality—not popularity alone.
4. Keep each profile compact: lens, diagnostic questions, best use, blind spot, source anchors.

## Quality check

Before responding, confirm:

- The selected people are relevant and non-redundant.
- Their frameworks changed the analysis rather than decorating it.
- The disagreement is real and decision-relevant.
- The final synthesis is actionable.
- Claims and quotes are properly sourced or labeled as inference.
