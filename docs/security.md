# Security and Public Boundary

Never commit credentials, cookies, authorization headers, custom voice identifiers, private chat IDs, personal absolute paths, provider response logs, downloaded media, generated outputs, virtual environments, browser profiles, or dependency directories.

Run the repository audit before every commit:

```bash
python3 scripts/audit_public_plugin.py
```

The audit checks the exact 20-Skill allowlist, metadata, sensitive assignments, personal and internal paths, forbidden build/output directories, relative links, asset provenance, and compressed package size.

Provider scripts support dry-run validation. CI and default smoke tests never call a paid API, log into an account, or publish content. Complete provider responses are not printed; runner stderr is redacted and truncated.

Publishing Skills, private KnowFlow operations, personal brand and voice presets, and private connectors belong in a future `content-studio-private` extension. See [private-extension-boundary.md](private-extension-boundary.md).

If a credential is ever committed, revoke it first, remove it from every reachable Git ref, force-push the coordinated rewrite, and verify both the current tree and remote reachable history.
