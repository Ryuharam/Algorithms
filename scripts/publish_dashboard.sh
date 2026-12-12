#!/usr/bin/env bash
# Only run in a disposable Actions checkout. Build each attempt on a fresh worktree.
set -euo pipefail
for attempt in 1 2 3; do
  git fetch origin refs/heads/main
  work=$(mktemp -d)
  git worktree add --detach "$work" FETCH_HEAD
  if (
    cd "$work" || exit 2
    python -B scripts/update_dashboard.py || exit 2
    shopt -s nullglob
    files=(README.md)
    for week in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]/; do
      files+=("${week}README.md" "${week}problems.yml" "${week}"*/.gitkeep)
    done
    git add -- "${files[@]}" || exit 2
    if git diff --cached --quiet; then exit 0; fi
    git -c user.name='github-actions[bot]' \
        -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
        commit -m 'docs: refresh study dashboard' || exit 2
    git push origin HEAD:main || exit 1
  ); then
    exit 0
  else
    result=$?
    if [ "$result" != 1 ]; then exit "$result"; fi
  fi
done
echo 'Dashboard push failed after three attempts.' >&2
exit 1
