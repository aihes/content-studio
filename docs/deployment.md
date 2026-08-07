# Release and Installation

The release surface is a Codex marketplace plugin, not a hosted API.

## Local Canary

1. Run `python3 scripts/audit_public_plugin.py` and `python3 scripts/smoke_test.py`.
2. Register this repository as a local marketplace.
3. Install `content-studio@content-studio-local`.
4. Start a new Codex task and confirm exactly 21 `content-*` Skills appear once.
5. Run representative image, asset, TTS dry-run, video initializer, and blog workflows.
6. Archive only the 21 migrated legacy source folders after canary success.

## Public Release

Tag only after manifest, Skill, syntax, security, provenance, smoke, and compressed-size checks pass. CI never calls paid APIs, logs into accounts, or publishes content.

Shared provider credentials and account actions are outside the public plugin boundary. If needed, implement them in a separately controlled private extension or gateway.
