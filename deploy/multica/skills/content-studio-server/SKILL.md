---
name: content-studio-server
description: Route Content Studio tasks on a Multica/Linux agent to native reasoning, existing restricted social connectors, the asynchronous host worker, or a verifiable Mac render-handoff package. Use for content research, assets, social cards, Provider-backed audio/3D/video shots, highlights, and heavyweight video workflows when Content Studio is installed on a server.
---

# Content Studio Server

Use this Skill as the first router for new content tasks. It does not replace the
21 public Content Studio Skills: select the matching public Skill for its creative
workflow, then use this layer only for execution and delivery.

## Route before executing

Run:

```bash
python3 scripts/content_studio_server.py route --skill <exact-content-skill-id>
```

The stable result is one of:

- `native`: complete the reasoning or writing in the Agent. ImageGen style and
  Ian illustration Skills produce a full prompt and asset manifest; the server
  must not claim that a raster image was generated.
- `host-connector`: use the restricted connector or host worker. X, YouTube and
  China social research should use the already-bound KnowFlow connector Skills.
- `render-handoff`: create a complete render package for the local Mac; never
  pretend Godot, Blender, Rhubarb, or full Remotion rendering happened on ECS.

Read [references/routing.md](references/routing.md) for the exact 21-Skill map.

## Submit host work

Only submit a paid action after the user explicitly confirms it. Preserve one
`request_id` across retries and status checks. The worker enforces one paid
submission per provider/request, no paid retries, and a daily CNY 50 ceiling.

```bash
python3 scripts/content_studio_server.py submit \
  --action licensed-media.search \
  --request-id <stable-id> \
  --input-json '{"query":"creator desk","providers":"pexels","types":"video"}'

python3 scripts/content_studio_server.py status --job-id <job-id>
python3 scripts/content_studio_server.py download --job-id <job-id> \
  --file-id <file-id> --output <workspace-relative-path>
```

For a paid action, add `--allow-paid` only after confirmation. Do not send
credentials, cookies, publish tokens, absolute paths, or arbitrary commands.
The client reads only the connector capability from its Agent environment.

## Create heavyweight render handoff

Stage only workspace-relative, non-symlink inputs:

```bash
python3 scripts/render_package.py \
  --skill content-prod-video-create-whiteboard-explainer \
  --project-id <safe-project-id> \
  --source <relative-source-or-project-dir> \
  --render-command 'content-studio run ...'
```

The package is written to
`artifacts/content-studio/<project-id>/render-package/` and contains copied
sources, SHA-256 hashes, licenses, prompts when supplied, a runtime lock,
`README_RENDER.md`, and `manifest.json`. Download it and render with local
Content Studio on macOS, then return the MP4 plus ffprobe and representative
frames.

## Safety and completion

- Research/download is not publishing. Publishing always needs separate,
  explicit authorization and is outside this bundle.
- Never place Provider keys in Multica `custom_env`, task output, prompts, logs,
  Git, or this Skill.
- A queued job is not success. Poll to `succeeded` or report the stable failure.
- Verify downloaded SHA-256 against the job result before declaring delivery.
- Report native reasoning, host execution, handoff generation, and local render
  as distinct evidence layers.
