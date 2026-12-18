#!/usr/bin/env bash
# Check the public line before anything is pushed (docs/how-to/update-the-public-repository.md).
# Usage: scripts/check_public_line.sh [public-branch] [full-branch]
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

PUBLIC=${1:-public}
FULL=${2:-main}
PRIVATE_ROOT=1ea20302f232b54fa5750667de5c63389b796a22
status=0
fail() { echo "public line: $*" >&2; status=1; }

git diff --quiet "$FULL" "$PUBLIC" || fail "$PUBLIC and $FULL hold different files"
if git cat-file -e "${PRIVATE_ROOT}^{commit}" 2>/dev/null &&
  git merge-base --is-ancestor "$PRIVATE_ROOT" "$PUBLIC"; then
  fail "$PUBLIC contains the private history"
fi
if git rev-list "$PUBLIC" | while read -r commit; do
  git ls-tree -r --name-only "$commit"
done | grep -E 'crop_temperature_concern2017\.csv$' >/dev/null; then
  fail "a commit on $PUBLIC holds the Concern crop table"
fi
# Blobs that may not be published (the old Concern table, the old GSOD station pages),
# listed on the maintainer's machine only; see the how-to for how the list is made.
BLOCKED=$(git rev-parse --git-common-dir)/info/public-blocked-blobs
if [ -f "$BLOCKED" ]; then
  if git rev-list --objects "$PUBLIC" | cut -d' ' -f1 | grep -xFf "$BLOCKED" >/dev/null; then
    fail "$PUBLIC holds a blob listed in $BLOCKED"
  fi
else
  echo "public line: no blocked-blob list at $BLOCKED; blob check skipped" >&2
fi
echo "public line: $(git rev-list --count "$PUBLIC") commits, $(git rev-list --max-parents=0 "$PUBLIC" | wc -l | tr -d ' ') root"
[ "$status" -eq 0 ] && echo "public line: clean"
exit "$status"
