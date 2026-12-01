#!/usr/bin/env bash
# Syncs the vault with its git remote. Usage: sync.sh pull | push
# Does nothing when vault.config.json > auto_sync is false, and pushes nothing until
# the vault has an 'origin' remote (see /setup).
# Failures are not silent: they go to .git/sync.log and show up as a warning in the session.
cd "${CLAUDE_PROJECT_DIR:-$(dirname "$0")/../..}" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
auto=$(python3 -I -c 'import json
try:
    print(json.load(open("vault.config.json")).get("auto_sync", True) is not False)
except Exception:
    print(True)' 2>/dev/null)
[ "$auto" = "False" ] && exit 0
LOG=.git/sync.log
log() { printf '%s %s\n' "$(date '+%F %T')" "$*" >> "$LOG"; }
warn() { log "ERROR: $1"; printf '{"systemMessage": "Second Brain sync: %s (details in .git/sync.log)"}\n' "$1"; exit 0; }
has_remote() { git remote get-url origin >/dev/null 2>&1; }
branch=$(git symbolic-ref --short HEAD 2>/dev/null || echo main)

case "${1:-}" in
  pull)
    has_remote || exit 0
    # merge, never rebase: local commits are never rewritten
    git pull --no-rebase --no-edit --quiet >>"$LOG" 2>&1 || warn "git pull failed, resolve it before editing"
    ;;
  push)
    git add -A
    if ! git diff --cached --quiet; then
      files=$(git diff --cached --name-only | head -5 | sed 's#.*/##' | paste -sd ', ' -)
      n=$(git diff --cached --name-only | wc -l | tr -d ' ')
      [ "$n" -gt 5 ] && files="$files +$((n - 5))"
      git commit -m "sync: $files" --quiet >>"$LOG" 2>&1 || warn "git commit failed"
    fi
    has_remote || exit 0
    if [ -z "$(git rev-parse --verify --quiet "origin/$branch")" ] || [ -n "$(git log "origin/$branch..HEAD" --oneline 2>/dev/null)" ]; then
      git push --quiet -u origin "$branch" >>"$LOG" 2>&1 || {
        # remote moved (another device): pull and try once more
        git pull --no-rebase --no-edit --quiet >>"$LOG" 2>&1 && git push --quiet >>"$LOG" 2>&1
      } || warn "git push failed, changes are only on this device"
    fi
    ;;
esac
exit 0
