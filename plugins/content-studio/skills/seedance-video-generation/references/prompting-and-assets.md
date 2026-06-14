# Prompting And Assets

## Public Assets

Seedance reference images/videos should be public URLs.

For local images that need a public URL, use the local OSS uploader:

```bash
python3 \
  <public-asset-uploader>/upload.py \
  path/to/first-frame.png path/to/last-frame.png
```

Use the returned OSS URLs in `--first-frame-url` and `--last-frame-url`.

Do not use private local paths, non-public TOS links, credentials, cookies, or internal-only URLs as Seedance inputs.

## Prompt Shape

Write short, concrete, shot-based prompts:

```text
Goal:
In the first two seconds, show the viewer what changed.

Visual:
Describe subject, scene, lighting, camera movement, and transformation.

Timing:
0-2s, 2-5s, 5-8s.

Boundaries:
No fake claims, no private user data, no readable incorrect text.

Audio:
Use generate_audio=false. Narration and BGM are added locally.
```

## First / Last Frame Pattern

Good use case:

- first frame: messy PDF / scattered materials / confusing state;
- last frame: clean online profile / organized dashboard / clear result;
- prompt: describe how the camera and objects transform between the two.

Keep important Chinese text, domains, and CTA outside Seedance. Add them later with local overlays.

## Commercial Lens Examples

OfferMe / resume site:

```text
Vertical 9:16 premium product commercial. First frame is a messy desk with scattered resume attachments and project notes. The camera slowly pushes in; paper sheets and digital cards lift into the air and arrange themselves into a clean online personal profile interface. Motion is elegant, realistic, and not magical. Warm morning desk light, subtle depth of field, premium tech commercial tone. End on the clean profile page composition from the last frame. No readable text, no logos, no fake offer claims.
```

AI learning:

```text
Vertical 9:16 editorial commercial. A desk full of saved AI tool cards becomes one clear task workflow. The camera follows the cards as they simplify into a four-step working path. Warm study lighting, modern illustration-to-motion feel, professional but calm. No readable text or logos.
```

Job search:

```text
Vertical 9:16 product metaphor video. A chaotic wall of job cards becomes a neat workbench sorted by city, role, batch, and deadline. Camera pans from confusion to clarity. Clean professional workspace, no unrealistic promises, no readable company names.
```
