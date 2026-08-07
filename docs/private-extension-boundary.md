# Future Private Extension Boundary

`content-studio-private` is a future, separately controlled plugin. It may depend on public Content Studio Skills but must not copy their implementation.

Private-only scope:

- account publishing for X, Xiaohongshu, YouTube, and Bilibili;
- KnowFlow YouTube operations;
- personal voice clones, robot identities, prompt presets, and brand defaults;
- private Lark groups, profiles, chat IDs, connectors, and internal endpoints;
- user-specific credentials and deployment runbooks.

The public plugin exposes stable Skill names, provider config locations, explicit output paths, and the shared JSON runner. A private extension should call those interfaces and keep all personal configuration in its own ignored storage.

This release defines the boundary only; it does not create or publish a private repository.
