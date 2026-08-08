# Third-Party Notices

Content Studio is distributed under the repository MIT license except where a bundled component carries its own license.

- `content-asset-video-video-highlight-skill` retains its upstream MIT license in the Skill directory.
- `content-prod-img-html-css-social-card-renderer` retains its upstream GNU AGPL-3.0 license in the Skill directory.
- Playwright is an install-time dependency pinned in the runtime lockfile and is not vendored. It is licensed under Apache-2.0.
- yt-dlp is downloaded only when the user explicitly runs the `media` or `all` setup profile. Its version, official release URL, size, and SHA-256 are pinned in `plugins/content-studio/runtime/tools.lock.json`; it is not vendored in the plugin. yt-dlp is published under the Unlicense and its executable carries bundled third-party notices.
- Rhubarb Lip Sync, ffmpeg, ffprobe, Node.js, Chromium, Blender, and Godot are discovered or installed separately and are not redistributed in this plugin.
- TwitterAPI.io and Cloudflare Kitesurf are optional external read-only services. Their clients, responses, credentials, and browser runtimes are not bundled in this plugin; users remain responsible for provider terms and usage charges.
- `content-prod-video-create-gamified-tutorial` bundles a curated CC0 runtime subset from Kenney's Modular Space Kit, UI Pack: Sci-Fi, Game Icons, Smoke Particle Pack, and Interface Sounds, plus Quaternius' Universal Animation Library 2 and Female Mannequin. Upstream license text is retained inside the starter pack.

Other bundled raster and SVG reference assets listed in `plugins/content-studio/asset-provenance.json`, including the Agent Workshop pixel pack, are original project-generated materials contributed for redistribution under MIT. No downloaded stock photo, third-party video, cookie, provider response, signed URL, or private production asset is bundled.
