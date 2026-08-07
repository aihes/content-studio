# Agent Workshop Asset Catalog

Canonical root:

```text
2d-assets/retro-pixel/agent-workshop/
```

Read `asset-manifest.json` for exact paths, pivots, frame rates, status, and license data. Use asset IDs in production selection files.

## Production robot actions

- `agent-robot-walk-upright-v4`: eight-frame upright walk at 4 FPS. Use for traversal, sequence, routing, progress, and moving between modules.
- `agent-robot-terminal-stable-v4`: four-frame stable terminal operation at 2 FPS. Use for tool calls, code execution, search, testing, shell work, and feedback.

Earlier v1-v3 robot exports are `legacy`. They remain for comparison and reconstruction but must not be selected automatically. The idle and awakened v3 previews can only be used after a per-project visual review.

## Runtime props

- `containment-pod-states`: isolation, permission boundaries, and safe execution.
- `container-module-states`: runtime environment and dependency packaging.
- `persistent-shell-states`: stateful command execution and accumulated context.
- `timeout-states`: latency, cancellation, failure, and bounded autonomy.
- `safe-execution-states`: verification, guardrails, and successful execution.
- `harness-rack-states`: tools, skills, MCP, search, edit, and test capabilities.

## Story props

- `dogfood-conveyor-states`: internal use, feedback collection, and iteration loops.
- `speed-radar-states`: faster execution, model upgrade, and productivity buffs.
- `unfinished-bridge-states`: a 20-30% product waiting for capability improvements.
- `dual-keys-states`: model capability plus business model or permission plus review.
- `control-tower-states`: parallel agents and task orchestration.
- `auto-accept-shields-states`: permission risk, audit, rollback, and safeguards.
- `judgement-tower-states`: human judgment, goals, constraints, and final responsibility.

## Reviewed variants

`scout`, `damaged`, and `ghost` preserve the older production-master geometry. Treat them as `legacy_review_required`:

- scout: investigation, retrieval, scanning, and evidence gathering;
- damaged: errors, unsafe execution, failed tests, and degraded state;
- ghost: history, replay, prior attempts, background agents, and parallel timelines.

Do not combine this library with polished 3D, hand-drawn line art, or high-saturation pixel packs in the same world unless the contrast is the lesson.
