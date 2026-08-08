# Provider configuration

| Provider | Environment | Types | Download policy |
| --- | --- | --- | --- |
| Pexels | `PEXELS_API_KEY` | image, video | Pexels License; preserve creator/source metadata. |
| Pixabay | `PIXABAY_API_KEY` | image, video | Pixabay Content License; preserve creator/source metadata. |
| Coverr | `COVERR_API_KEY`, optional `COVERR_APP_ID` | video | Coverr API License; preserve Coverr attribution and source metadata. |
| Freesound | `FREESOUND_API_KEY`, optional `FREESOUND_OAUTH_TOKEN` | audio | Token searches previews; OAuth downloads originals. Exclude NC/unknown from automatic original download. |
| Unsplash | `UNSPLASH_ACCESS_KEY` | image | Keep previews remote; call `download_location` when a selected image is downloaded. |
| Openverse | optional `OPENVERSE_CLIENT_ID`, `OPENVERSE_CLIENT_SECRET` | image, audio | Anonymous search works at lower limits. Evaluate each Creative Commons license. |
| Wikimedia Commons | none | image, video, audio | Evaluate per-file license metadata and attribution. |
| GIPHY | `GIPHY_API_KEY` | gif | Preview-only; show GIPHY attribution. |
| Adobe Stock | `ADOBE_STOCK_API_KEY`, `ADOBE_STOCK_PRODUCT` | placeholder | Never purchase or download automatically. |
| Shutterstock | `SHUTTERSTOCK_CLIENT_ID`, `SHUTTERSTOCK_CLIENT_SECRET` | placeholder | Never purchase or download automatically. |

Put these values in `~/.config/content-studio/media-assets.env` or the process environment. The CLI searches only configured providers, records missing-provider status in the manifest, and continues when another provider fails. Private media libraries and account-specific connectors belong in a private extension.
