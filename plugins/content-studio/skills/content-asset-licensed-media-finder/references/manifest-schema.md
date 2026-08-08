# Manifest schema

`asset-manifest.json` has this stable top-level shape:

```json
{
  "version": 1,
  "query": "developer using AI",
  "types": ["video", "image"],
  "generatedAt": "ISO-8601",
  "providers": [{"provider": "pexels", "status": "passed", "message": "..."}],
  "assets": []
}
```

Every asset contains:

- `key`: stable `<provider>:<assetId>` selection handle.
- `provider`, `assetId`, `type`, `title`, `creator`, `sourceUrl`.
- `previewUrl`, optional `downloadUrl`, optional `localPreviewPath`, `previewCached`.
- `width`, `height`, `duration`, `orientation` when supplied by the provider.
- `license`, `licenseUrl`, `attribution`, `attributionRequired`.
- `commercialUse`, `modificationAllowed`, and `eligibility`: `usable`, `conditional`, or `preview_only`.
- `selected`, optional `localOriginalPath`, and `usedIn`.

Do not add API keys, OAuth tokens, signed URLs containing credentials, or raw provider responses.
