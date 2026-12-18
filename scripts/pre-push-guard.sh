#!/usr/bin/env bash
# Git pre-push hook: refuse any push that would publish the maintainer's full local
# history, which holds material that may not be published (see
# docs/how-to/update-the-public-repository.md). Only the public line may be pushed.
#
# Install on the maintainer's machine (the hook is not tracked by git):
#   cp scripts/pre-push-guard.sh .git/hooks/pre-push && chmod +x .git/hooks/pre-push
# In any other clone the private root commit does not exist and the guard only checks
# for blocked file names.
set -euo pipefail

PRIVATE_ROOT=1ea20302f232b54fa5750667de5c63389b796a22
BLOCKED_NAME='crop_temperature_concern2017\.csv$'
ZERO=0000000000000000000000000000000000000000

status=0
while read -r local_ref local_sha _remote_ref _remote_sha; do
  [ "$local_sha" = "$ZERO" ] && continue # deleting a branch publishes nothing
  if git cat-file -e "${PRIVATE_ROOT}^{commit}" 2>/dev/null &&
    git merge-base --is-ancestor "$PRIVATE_ROOT" "$local_sha"; then
    echo "pre-push guard: refused $local_ref: it contains the private local history" \
      "(root ${PRIVATE_ROOT:0:7}). Push only the public line." >&2
    status=1
    continue
  fi
  if git rev-list "$local_sha" | while read -r commit; do
    git ls-tree -r --name-only "$commit"
  done | grep -E "$BLOCKED_NAME" >/dev/null; then
    echo "pre-push guard: refused $local_ref: a commit in it holds the Concern crop table." >&2
    status=1
  fi
done
exit "$status"
