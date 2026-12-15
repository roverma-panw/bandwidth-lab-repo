#!/usr/bin/env bash
# Re-creates the two test issues of use case 1 in YOUR copy of this repo. Needs the GitHub CLI (gh) signed in.
# Usage: scripts/create_issues.sh OWNER/REPO
set -euo pipefail
repo="${1:?usage: create_issues.sh OWNER/REPO}"
cd "$(dirname "$0")/../github-issues"
t1="$(head -n 1 issue-01.md | sed 's/^# //')"; t2="$(head -n 1 issue-02.md | sed 's/^# //')"
n1="$(gh issue create -R "$repo" -t "$t1" -F <(tail -n +3 issue-01.md) | grep -o '[0-9]*$')"
for c in issue-01-comment-*.md; do gh issue comment "$n1" -R "$repo" -F "$c"; done
n2="$(gh issue create -R "$repo" -t "$t2" -F <(tail -n +3 issue-02.md) | grep -o '[0-9]*$')"
gh issue comment "$n2" -R "$repo" -F issue-02-comment-last.md
echo "Created issue #$n1 (normal) and #$n2 (vendor). The plan expects them to be #1 and #2 in a new repo."
