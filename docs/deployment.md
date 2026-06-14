# Deployment

The first deployable surface is documentation, not an API service.

## GitHub Pages

Publish this repository's Markdown docs with GitHub Pages or a static site generator.

## Vercel

Vercel can host a documentation site for install steps, environment configuration, and workflow examples.

## Future Gateway

If the team needs shared paid-provider credentials, create a separate private service such as `content-studio-gateway`.

The gateway can own provider keys, quotas, auth, and audit logs. This plugin repository should remain key-free.
