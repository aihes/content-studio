# Content Studio 0.3.1 server routing

| Skill | Mode | Server behavior |
|---|---|---|
| `content-asset-img-imagegen-style-library` | native | Choose style and produce prompt; raster render is a Mac handoff. |
| `content-asset-licensed-media-finder` | host-connector | Worker action `licensed-media.search`. |
| `content-asset-video-video-highlight-skill` | host-connector | Worker actions `highlight.probe` / `highlight.cut`. |
| `content-asset-x-toolkit` | host-connector | Existing `knowflow-x-connector`; public read-only only. |
| `content-asset-youtube-toolkit` | host-connector | Existing `knowflow-youtube-connector`; public read-only only. |
| `content-idea-ai-news-radar` | native | Source-grounded four-line AI news research. |
| `content-idea-china-social-radar` | host-connector | Existing `knowflow-china-social-connector`; TikHub only when needed. |
| `content-idea-living-minds-council` | native | Source-grounded multi-perspective memo. |
| `content-prod-blog-content-creator` | native | Research-backed Markdown article. |
| `content-prod-img-html-css-social-card-renderer` | host-connector | Worker action `social-card.render` with system Chromium. |
| `content-prod-img-imagegen-ian-xiaohei-illustrations` | native | Produce prompt and asset manifest; raster render is a Mac handoff. |
| `content-prod-model3d-seed3d-model-generation` | host-connector | Paid worker action `seed3d.generate`. |
| `content-prod-music-doubao-music-generation` | host-connector | Paid worker action `music.generate`. |
| `content-prod-video-add-robot-presenter-overlay` | render-handoff | Mac/Rhubarb package. |
| `content-prod-video-compose-remotion-video` | render-handoff | Mac/full Remotion package. |
| `content-prod-video-create-gamified-tutorial` | render-handoff | Mac/Godot package. |
| `content-prod-video-create-retro-pixel-explainer` | render-handoff | Mac render package. |
| `content-prod-video-create-shape-morph-effect` | render-handoff | Mac render package. |
| `content-prod-video-create-whiteboard-explainer` | render-handoff | Mac render package. |
| `content-prod-video-generate-seedance-shot` | host-connector | Paid worker action `seedance.generate`. |
| `content-prod-voice-doubao-tts-generation` | host-connector | Paid worker action `tts.generate`. |

The server bundle itself is deployment glue and is not included in the public
plugin's count of 21 Skills.
