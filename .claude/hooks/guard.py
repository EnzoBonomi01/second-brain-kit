#!/usr/bin/env python3
"""Hook entry point for Edit/Write/MultiEdit. Reads the hook JSON on stdin.

  guard.py pre   PreToolUse: block edits to existing files in Processed/ (immutable archive).
  guard.py post  PostToolUse: lint the file just written; exit 2 sends errors back to the agent.
  guard.py stop  Stop: lint everything changed this session, then sync. Blocks the stop once
                 if there are violations, so the agent fixes them before the push.
"""
import json
import os
import subprocess
import sys

HOOKS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HOOKS))
LINT = os.path.join(HOOKS, "vault-lint.py")


def lint(*args):
    return subprocess.run([sys.executable, "-I", LINT, *args], capture_output=True, text=True)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    path = (data.get("tool_input") or {}).get("file_path", "")
    relp = os.path.relpath(os.path.abspath(path), ROOT).replace(os.sep, "/") if path else ""

    if mode == "pre":
        if relp.startswith("Processed/") and os.path.exists(path):
            print(f"Blocked: {relp} is in Processed/, the raw and immutable record. "
                  "New files may be archived there (mv from Inbox/), but existing ones are never edited. "
                  "Put new information in Notes/, Projects/ or memory/.", file=sys.stderr)
            return 2
        return 0

    if mode == "post":
        if not relp or relp.startswith(".."):
            return 0
        r = lint(path)
        if r.returncode:
            sys.stderr.write(r.stderr)
            return 2
        return 0

    if mode == "stop":
        r = lint("--changed")
        if r.returncode and not data.get("stop_hook_active"):
            sys.stderr.write(r.stderr + "Fix these items; the sync runs afterwards.\n")
            return 2
        sync = subprocess.run(["bash", os.path.join(HOOKS, "sync.sh"), "push"], capture_output=True, text=True)
        sys.stdout.write(sync.stdout)
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
