#!/bin/bash
# Daily refresh from the Mac, run by launchd (~/Library/LaunchAgents/local.veronavo.update.plist).
#
# Why this exists: The Space's API sits behind Cloudflare, which refuses GitHub's
# runners (HTTP 403) but answers a home connection. The GitHub workflow keeps
# refreshing everything else; this run is what brings The Space up to date.
#
# It does the same as the workflow: rebuild, commit and push if anything changed,
# and publish a release when showtimes appeared or disappeared.
#
# Log: ~/Library/Logs/veronavo-update.log

set -uo pipefail
export PATH="/Library/Frameworks/Python.framework/Versions/3.15/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO" || exit 1
echo "=== $(date '+%Y-%m-%d %H:%M:%S') mac update in $REPO"

# Never touch work in progress: if someone is editing the clone, skip this run.
if [ -n "$(git status --porcelain)" ]; then
  echo "working tree has uncommitted changes - skipping this run"
  git status --short
  exit 0
fi
git checkout -q main || exit 1
git pull -q --ff-only || { echo "could not fast-forward main - skipping"; exit 1; }

rebuild() {
  python3 build/update.py
  local code=$?
  if [ $code -ne 0 ]; then echo "update.py exited $code - nothing published"; fi
  return $code
}

rebuild || exit 1
if [ -z "$(git status --porcelain)" ]; then
  echo "no change in the listings - nothing to commit"
  exit 0
fi

SUMMARY="$(cat build/summary.txt 2>/dev/null || echo 'schedule refreshed')"
git add -A
git commit -q -m "Refresh schedule from the Mac: ${SUMMARY}"
if ! git push -q; then
  # The workflow pushed meanwhile. Our commit holds only generated files, so drop
  # it, take theirs, and rebuild on top rather than merging generated output.
  echo "push rejected - rebuilding on top of the newer remote"
  git reset -q --hard origin/main
  git pull -q --ff-only || exit 1
  rebuild || exit 1
  [ -z "$(git status --porcelain)" ] && { echo "nothing left to add"; exit 0; }
  SUMMARY="$(cat build/summary.txt 2>/dev/null || echo 'schedule refreshed')"
  git add -A
  git commit -q -m "Refresh schedule from the Mac: ${SUMMARY}"
  git push -q || { echo "push failed again - giving up until tomorrow"; exit 1; }
fi
echo "pushed: ${SUMMARY}"

if [ -f build/release-notes.md ]; then
  TAG="schedule-$(date -u +%Y%m%d-%H%M)"
  gh release create "$TAG" --repo Gabrielense/veronavo \
    --title "Verona original-language schedule - ${SUMMARY}" \
    --notes-file build/release-notes.md && echo "released $TAG"
fi
