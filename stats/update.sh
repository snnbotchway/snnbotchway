#!/usr/bin/env bash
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
