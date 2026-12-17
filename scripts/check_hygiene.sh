#!/usr/bin/env bash
# Fail if files known to git contain private network addresses or obvious
# credentials. This repository is meant to be public.
# Patterns avoid \b: git grep -E does not support it on every platform.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

status=0
check() {
  local label=$1 pattern=$2
  if git grep --untracked -nIE "$pattern" -- . ':!scripts/check_hygiene.sh' ':!uv.lock'; then
    echo "hygiene: found $label (above)" >&2
    status=1
  fi
}

check "a private IPv4 address" '(^|[^0-9.])(10\.[0-9]{1,3}|192\.168|172\.(1[6-9]|2[0-9]|3[01]))\.[0-9]{1,3}\.[0-9]{1,3}([^0-9]|$)'
check "an AWS access key id" 'AKIA[0-9A-Z]{16}'
check "a private key" 'BEGIN [A-Z ]*PRIVATE KEY'
check "a Hugging Face or GitHub token" '(hf_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,})'

if [ "$status" -eq 0 ]; then echo "hygiene: clean"; fi
exit "$status"
