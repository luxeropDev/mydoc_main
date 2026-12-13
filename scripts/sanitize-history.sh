#!/usr/bin/env bash
# Build a SANITIZED copy of this repository's full history for public release.
#
#   scripts/sanitize-history.sh <source-repo> <dest-dir>
#
# * Works ONLY on a fresh `git clone --no-local` in <dest-dir>; the source repository, its branches,
#   history and remotes are never modified. Nothing is pushed.
# * Keeps every real commit (empty-after-filter commits are kept: --prune-empty never), so the
#   development history stays intact; commit SHAs change (expected after a rewrite).
# * Removes from ALL commits: every *.db/*.sqlite* file (backend/data/mydoc_local.db had patient data)
#   and the QA screenshots that showed a patient's full name.
# * Replaces the historical MyDoc API token (read at runtime from backend/.env MYDOC_API_TOKEN, never
#   printed or stored in the repo) with a placeholder in every file version.
# * Removes the organizer's case document (MEDTECH_HACKATHON_MYDOC_FULL.md, with Google Drive links)
#   from ALL commits, and strips any Google Drive link / local /home/<user> path that may remain elsewhere.
# * Optional: SANITIZE_MAILMAP=/path/to/mailmap (kept OUTSIDE the repo) rewrites author/committer emails,
#   e.g. "luxeropdev <ID+login@users.noreply.github.com> <old@email>". Names, dates and order are kept.
# Requires git-filter-repo (Arch: sudo pacman -S git-filter-repo, or pip install git-filter-repo).
set -euo pipefail

SRC="$(cd "${1:?source repo}" && pwd)"
DEST="${2:?destination directory}"
GFR="${GIT_FILTER_REPO:-$(command -v git-filter-repo || true)}"
[[ -n "$GFR" ]] || { echo "git-filter-repo not found (set GIT_FILTER_REPO=/path)"; exit 1; }
[[ -e "$DEST" ]] && { echo "$DEST exists — choose a new directory"; exit 1; }

PII_SCREENSHOTS=(
  artifacts/qa/android/ai/01_ai_protocol_input.png
  artifacts/qa/android/ai/02_ai_loading.png
  artifacts/qa/android/ai/03_ai_protocol_draft.png
  artifacts/qa/android/doctor/03_doctor_patient_card_test_patient.png
  artifacts/qa/android/protocol/01_protocol_editor.png
  artifacts/qa/android/protocol/02_protocol_saved_local.png
  artifacts/qa/android/protocol/03_protocols_list_filters.png
  artifacts/qa/android/protocol/04_protocol_reopened_after_restart.png
  artifacts/qa/android/protocol/05_complete_confirm_dialog.png
  artifacts/qa/android/protocol/06_protocol_completed_local.png
)

ORGANIZER_DOCS=(MEDTECH_HACKATHON_MYDOC_FULL.md)

TMP="$(mktemp -d)"; chmod 700 "$TMP"; trap 'rm -rf "$TMP"' EXIT
REPLACE="$TMP/replace.txt"; : >"$REPLACE"; chmod 600 "$REPLACE"
TOKEN="$(sed -n 's/^MYDOC_API_TOKEN=//p' "$SRC/backend/.env" 2>/dev/null | tr -d '"'"'"' \r' | head -1)"
if [[ -n "$TOKEN" && "$TOKEN" != replace-with* ]]; then
  printf '%s==>%s\n' "$TOKEN" "<MYDOC_API_TOKEN_REDACTED>" >"$REPLACE"
else
  echo "WARNING: no MYDOC_API_TOKEN in $SRC/backend/.env — token replacement skipped"
fi
unset TOKEN
printf '%s\n' 'regex:https?://(drive|docs)\.google\.com/[^\s)>\]"]+==><ORGANIZER_LINK_REMOVED>' \
  'regex:/home/[A-Za-z0-9_.-]+/==>~/' >>"$REPLACE"

SRC_HEAD="$(git -C "$SRC" rev-parse HEAD)"
SRC_COUNT="$(git -C "$SRC" rev-list --count --all)"

git clone --quiet --no-local "$SRC" "$DEST"
cd "$DEST"
# bring every source branch/tag into the clone (not only the default branch)
for ref in $(git -C "$SRC" for-each-ref --format='%(refname:short)' refs/heads); do
  git show-ref --verify --quiet "refs/heads/$ref" || git branch --quiet "$ref" "origin/$ref"
done
git fetch --quiet --tags origin

args=(--force --prune-empty never --prune-degenerate never --invert-paths
      --path-glob '*.db' --path-glob '*.db-wal' --path-glob '*.db-shm'
      --path-glob '*.sqlite' --path-glob '*.sqlite3')
for p in "${PII_SCREENSHOTS[@]}" "${ORGANIZER_DOCS[@]}"; do args+=(--path "$p"); done
[[ -s "$REPLACE" ]] && args+=(--replace-text "$REPLACE")
if [[ -n "${SANITIZE_MAILMAP:-}" ]]; then
  [[ -f "$SANITIZE_MAILMAP" ]] || { echo "SANITIZE_MAILMAP file not found"; exit 1; }
  args+=(--mailmap "$SANITIZE_MAILMAP")
fi
"$GFR" "${args[@]}" >/dev/null

git reflog expire --expire=now --all
git gc --quiet --prune=now --aggressive

echo "source : HEAD $SRC_HEAD, $SRC_COUNT commits (unchanged)"
echo "cleaned: $DEST, $(git rev-list --count --all) commits, refs:"
git for-each-ref --format='  %(refname)'
echo "remotes: $(git remote | tr '\n' ' ')(none = cannot be pushed by accident)"
