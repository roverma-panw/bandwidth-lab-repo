#!/usr/bin/env bash
# Re-creates the five test issues (use cases 1, 3 and 4) in YOUR copy of this repo. Needs the GitHub CLI (gh) signed in.
# Usage: scripts/create_issues.sh OWNER/REPO   (run it on a new repo with no issues, so the numbers are #1 to #5)
set -euo pipefail
repo="${1:?usage: create_issues.sh OWNER/REPO}"
cd "$(dirname "$0")/../github-issues"
for k in 01 02 03 04 05; do
  title="$(head -n 1 issue-$k.md | sed 's/^# //')"
  n="$(gh issue create -R "$repo" -t "$title" -F <(tail -n +3 issue-$k.md) | grep -o '[0-9]*$')"
  for c in $(ls issue-$k-comment-*.md 2>/dev/null | sort); do gh issue comment "$n" -R "$repo" -F "$c" >/dev/null; done
  echo "Created issue #$n ($title)"
done
