# Seed3D Troubleshooting

## Upstream Cannot Fetch The Image

Symptom: the task reports a resource-fetch timeout or cannot access the input URL.

Action: stop retrying that URL. Upload the local image through the existing OSS uploader and submit the new mainland-reachable HTTPS URL. A Singapore TOS or short-lived private URL may be reachable locally but unavailable to the upstream worker.

## Model Looks White In Blender

First switch the viewport from Solid to Material Preview or Rendered. A white Solid viewport does not prove that textures are missing. Then inspect material nodes, image count, packed resources, and the rendered contact sheet.

## ZIP Layout Changed

The preferred asset is `pbr/mesh_textured_pbr.glb`. The script falls back to the first GLB if needed. If no GLB exists, preserve the ZIP and redacted responses, then stop instead of inventing a conversion.

## Blender Reports Success But Files Are Missing

Blender can return exit code 0 even after a Python traceback. The wrapper therefore scans output for tracebacks and requires every expected file to exist and be non-empty. Treat a missing `.blend`, GLB, MP4, or contact sheet as failure.

## Character Cannot Walk

This is expected for an unrigged Seed3D result. Inspect whether the character is one fused mesh, separate rigid parts, or suitable for deformation. Use a dedicated Rig/IK workflow; for robots and armor, separate-part parenting and joint constraints are usually safer than automatic human weights.

## Signed Download Expired

Do not persist or publish the signed URL. Poll the task again if supported, or use the already downloaded ZIP. Keep only redacted response logs.

## Preview Is Blank Or Badly Framed

Verify that Blender preparation completed and preview the compatible GLB rather than an unnormalized raw asset. Check target height, ground alignment, mesh count, camera framing, and actual rendered pixels before accepting the preview.
