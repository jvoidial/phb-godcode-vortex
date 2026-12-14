#!/usr/bin/env bash

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." && pwd)"
cd "$ROOT" || exit 0

# Run documentation updater
bash gcs/scripts/update_docs.sh >/dev/null 2>&1

# Stage changes silently
git add README.md installer.sh >/dev/null 2>&1

# Only commit if there are changes
if ! git diff --cached --quiet; then
    git commit -m "Auto-sync: updated README + installer" >/dev/null 2>&1
    git push >/dev/null 2>&1
    echo "[PHB] Auto-sync: pushed updated docs."
else
    echo "[PHB] Auto-sync: no changes."
fi
