# Security

Content Studio is intended to be safe to share with a team and upload to GitHub.

## Never Commit

- `.env` or `*.env` files with real values
- API keys
- access tokens
- cookies
- bearer tokens
- generated media
- downloaded source clips
- provider logs
- personal absolute paths

## Required Checks

Run these checks before committing:

```bash
rg -n -i "api[_-]?key|secret|token|cookie|authorization|bearer|password|<personal-absolute-path>|sso[_-]access[_-]token" .
find . -type f -size +20M -print
```

The sensitive scan should only show `.env.example`, docs, or placeholder text.

## Publishing Boundary

This repository does not ship Xiaohongshu, YouTube, HeyGen, or other account publishing automation. Publishing requires account credentials and should live in a separate private plugin or team gateway.

## Seedance Boundary

Seedance is a paid generation workflow. Use it selectively for premium B-roll or validated topics. Do not regenerate paid video just to fix audio, subtitles, ambience, or encoding; repair those locally.
