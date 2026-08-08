#!/usr/bin/env python3
import argparse
import json
import os
import shlex
import subprocess


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a user-configured macOS SSH render host and its tools.")
    parser.add_argument("--host", default=os.environ.get("CONTENT_STUDIO_RENDER_HOST"))
    parser.add_argument("--asset-library", default=os.environ.get("CONTENT_STUDIO_ASSET_LIBRARY", ""))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.host:
        parser.error("pass --host or set CONTENT_STUDIO_RENDER_HOST")
    command = r'''GODOT=$(command -v godot || command -v godot4 || true)
test -n "$GODOT" || GODOT=$(find /Applications -maxdepth 5 -type f -path '*/Contents/MacOS/Godot' -print -quit 2>/dev/null)
BLENDER=$(command -v blender || true)
test -n "$BLENDER" || BLENDER=$(find /Applications -maxdepth 5 -type f -path '*/Contents/MacOS/Blender' -print -quit 2>/dev/null)
printf 'godot='; if test -n "$GODOT"; then "$GODOT" --version 2>/dev/null; else echo missing; fi
printf 'blender='; if test -n "$BLENDER"; then "$BLENDER" --version 2>/dev/null | head -1; else echo missing; fi
df -h / | tail -1'''
    if args.asset_library:
        quoted = shlex.quote(args.asset_library)
        command += f"\nprintf 'assets='; test -d {quoted} && echo ok || echo missing"
    if args.dry_run:
        result = {"host": args.host, "command": command, "executed": False}
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result)
        return 0
    proc = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", args.host, command], capture_output=True, text=True)
    result = {"host": args.host, "ok": proc.returncode == 0, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result)
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
