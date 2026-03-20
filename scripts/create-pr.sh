#!/bin/sh
# Create a CI branch and open a PR via gh
BRANCH=ci/full-tests
git checkout -b "$BRANCH"
git add -A
git commit -m "CI: full test suite + artifacts"
git push --set-upstream origin "$BRANCH"
if command -v gh >/dev/null 2>&1; then
  gh pr create --title "CI: full test suite + artifacts" --body "Adds matrix, cache, Redis preload test, artifacts" --base main
else
  echo "Branch pushed. Create a PR on GitHub or install gh to open it from CLI."
fi
