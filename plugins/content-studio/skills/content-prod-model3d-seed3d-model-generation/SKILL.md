---
name: content-prod-model3d-seed3d-model-generation
description: Generate static PBR 3D assets from local or public images with Shengsuanyun bytedance/doubao-seed3d, then normalize, package, preview, and validate them for Blender and video production. Use for requests such as Seed3D modeling, image-to-3D, GLB generation, Blender-ready character assets, or preparing a Seed3D result for later animation.
---

# Seed3D Model Generation

Turn a reference image into a validated PBR GLB and, by default, a Blender-ready asset bundle with a turntable preview. Seed3D creates a static model; it does not create a rigged or animation-ready character by itself.

## Workflow

1. Inspect the input using [input-preparation.md](references/input-preparation.md). Prefer one subject, a complete silhouette, little occlusion, a clean background, and a front or three-quarter view.
2. Establish the output directory and show the user the model, input, subdivision, target height, and output path before a paid submission.
3. Treat an explicit request to "generate", "call", or "test" Seed3D as paid-task authorization. Otherwise, ask for confirmation before submitting.
4. Run the unified script. For local files it uses the existing `oss-uploader` to obtain a mainland-reachable HTTPS URL.
5. Validate `result.json`, the GLB header, Blender deliverables, preview video, and contact sheet.
6. If animation is requested, inspect the mesh structure and propose a separate Rig/IK step. Do not imply that the raw Seed3D output can already walk or act.

## Generate And Prepare

```bash
<plugin-root>/bin/content-studio run \
  --output-dir PATH \
  content-prod-model3d-seed3d-model-generation seed3d_generate.py -- \
  INPUT_IMAGE_OR_URL \
  --output-dir PATH \
  --name luna \
  --subdivision medium \
  --height 1.8 \
  --prepare-blender \
  --preview
```

Use the shared runner so the Skill receives only its Seed3D variables from the user-level `.env` or `shengsuanyun.env`.

Defaults are model `bytedance/doubao-seed3d`, medium subdivision, GLB output, and a target height of 1.8 meters. Do not use old date-suffixed model IDs.

Use `--dry-run` to inspect directories and payload without upload or paid generation. Use `--existing-result ZIP_OR_GLB` to rebuild an existing result without submitting another task.

## Deliverables

```text
<output-dir>/
├── input/
├── logs/
│   ├── request.json
│   ├── create-response.json
│   └── latest-response.json
├── raw/<name>-seed3d.zip
├── model/pbr/mesh_textured_pbr.glb
├── ready-to-use/
│   ├── <name>-ready.blend
│   ├── <name>-compatible.glb
│   └── <name>-asset-info.json
├── preview/
│   ├── <name>-turntable.mp4
│   ├── <name>-contact-sheet.png
│   └── keyframes/
└── result.json
```

The ZIP, API response shape, or preview may omit files that were not requested. `result.json` is the machine-readable source of truth.

## Rigging Boundary

- Treat the output as a static PBR asset.
- For organic humanoids, inspect topology and pose before choosing automatic rigging and skin weights.
- For rigid armor or robot characters, prefer separate-part parenting, mechanical joints, or constrained IK over forced human automatic weights.
- Preserve the unrigged compatible GLB as the rollback asset.

## Failure Recovery

Read [troubleshooting.md](references/troubleshooting.md) before retrying. If Shengsuanyun reports a resource-fetch timeout, do not resubmit the same URL; re-host the image on mainland-reachable HTTPS OSS first.

## Security

- Never write API keys, Authorization headers, cookies, or long-lived credentials into this Skill or output logs.
- Redact query strings from signed result URLs in persisted responses.
- Do not copy user models, textures, source images, or signed downloads into the Skill directory.
- Keep paid-task submission distinct from free local preparation and preview operations.
