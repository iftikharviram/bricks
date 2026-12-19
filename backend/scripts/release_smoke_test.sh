#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost}"

check() {
  local path="$1"
  local expected="$2"
  local body
  body="$(curl -fsS "$BASE_URL$path")"
  if [[ "$body" != *"$expected"* ]]; then
    echo "Smoke test failed: $path"
    echo "$body"
    exit 1
  fi
  echo "OK $path"
}

check /health '"status":"ok"'
check /health/db '"database":"ok"'

echo "Release smoke tests passed."
