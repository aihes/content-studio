# Multica server target

This deployment layer keeps the 21 public plugin Skills unchanged and adds one
separate `content-studio-server` orchestration Skill. Provider credentials are
loaded only by `content-studio-worker.service` from the root-owned mode-0600
`/etc/content-studio.env` file.

The worker listens on loopback, accepts a separate bearer capability from
KnowFlow, executes one job at a time, and stores its SQLite ledger and temporary
artifacts under `/var/lib/content-studio`. Paid actions require `allow_paid=true`,
reserve their conservative cost upper bound before submission, never retry, and
cannot exceed CNY 50 per Asia/Shanghai day.

Install releases under `/opt/content-studio/releases/<commit>/`, point
`/opt/content-studio/current` at the chosen release atomically, and run:

```bash
CONTENT_STUDIO_RUNTIME_HOME=/opt/content-studio/runtime/0.3.1 \
CONTENT_STUDIO_CHROMIUM_PATH=/usr/bin/chromium-browser \
/opt/content-studio/current/plugins/content-studio/bin/content-studio setup --profile server
```

Do not install Godot, Blender, Rhubarb, or a Playwright browser. Those six video
workflows return a render package for a Mac Content Studio runtime.
