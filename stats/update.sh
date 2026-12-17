#!/usr/bin/env bash
# Daily refresh, run from its own clone of main (the service resets it first), so it never
# commits to a branch someone is working on. Commits use an identity no GitHub account owns, so they
# add nothing to the contribution graph.
set -euo pipefail

cd "$(dirname "$0")/.."
uv run --frozen python -I stats/collect.py
uv run --frozen python -I stats/render.py

git add stats/stats.json assets README.md
if git diff --cached --quiet; then
  exit 0
fi
git -c user.name="Profile stats" -c user.email="profile-stats@snnbotchway.invalid" \
  commit --quiet -m "Refresh shipping stats"
git push --quiet origin HEAD:main
