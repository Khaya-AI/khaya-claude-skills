#!/usr/bin/env bash
# Build uploadable .skill packages (zip archives) from the skill directories.
set -euo pipefail
cd "$(dirname "$0")"

# Every skill ships its own copy of scripts/_khaya.py; refuse to build if they drifted.
ref=plugins/khaya-ai/skills/khaya-translate/scripts/_khaya.py
for copy in plugins/khaya-ai/skills/*/scripts/_khaya.py; do
  if ! cmp -s "$ref" "$copy"; then
    echo "error: $copy differs from $ref; keep all _khaya.py copies identical" >&2
    exit 1
  fi
done

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p dist
for skill in plugins/khaya-ai/skills/*/; do
  name=$(basename "$skill")
  (cd "plugins/khaya-ai/skills" && zip -qr "$TMP/$name.skill" "$name" -x "*/__pycache__/*" "*.pyc")
  cp "$TMP/$name.skill" "dist/$name.skill"
  echo "built dist/$name.skill"
done
