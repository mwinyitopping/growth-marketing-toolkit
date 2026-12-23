#!/bin/sh
# Copy the shared files into each skill, so every skill works on its own.
set -e
cd "$(dirname "$0")"
for skill in skills/*/; do
  mkdir -p "$skill/scripts" "$skill/references"
  cp shared/growth_common.py shared/growth_log.py "$skill/scripts/"
  cp shared/evidence-and-risk.md shared/facts.md "$skill/references/"
done
