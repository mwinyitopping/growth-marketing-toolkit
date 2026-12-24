#!/bin/sh
# Copy the shared files into each skill, so every skill works on its own.
set -e
cd "$(dirname "$0")"
for skill in skills/*/; do
  [ "$skill" = skills/business-setup/ ] && continue  # it needs no shared files
  mkdir -p "$skill/scripts" "$skill/references"
  cp shared/growth_common.py shared/growth_log.py "$skill/scripts/"
  cp shared/evidence-and-risk.md shared/facts.md "$skill/references/"
done
for name in growth-research growth-measure; do
  cp shared/campaign-id.md "skills/$name/references/"
done
