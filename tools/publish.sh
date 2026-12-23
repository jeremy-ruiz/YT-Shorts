#!/usr/bin/env bash
# Publish one rendered episode to every platform that is set up, comment the links on the issue and record it.
# Usage: tools/publish.sh ep05 <issue> [label for the comment]     (platform secrets come from the environment)
set -uo pipefail
ep="$1"; issue="$2"; what="${3:-$ep}"
repo="${GITHUB_REPOSITORY:-jeremy-ruiz/YT-Shorts}"
gh issue comment "$issue" --body "🚀 $what wird jetzt gepostet …"
git fetch -q --depth=1 origin renders && git show "FETCH_HEAD:renders/$ep.mp4" > "/tmp/$ep.mp4" || {
  gh issue comment "$issue" --body "❌ Kein Video für $ep gefunden."; exit 1; }
rm -f /tmp/retry_platforms
VIDEO_URL="https://raw.githubusercontent.com/$repo/renders/renders/$ep.mp4" \
  python -m agents.publish.run "episodes/$ep.json" "/tmp/$ep.mp4" ${PLATFORMS:-} > /tmp/result.md
status=$?
{ echo "### Veröffentlicht: $what"; echo; cat /tmp/result.md
  echo "- 📥 Video für Snapchat: https://github.com/$repo/raw/renders/renders/$ep.mp4"; } > /tmp/comment.md
gh issue comment "$issue" --body-file /tmp/comment.md
if [ $status -eq 0 ]; then
  git config user.name "brickhollow-bot"; git config user.email "brickhollow-bot@users.noreply.github.com"
  git pull -q origin main
  echo "$ep" >> published.txt && git add published.txt
  if grep -qx tiktok /tmp/retry_platforms 2>/dev/null; then
    echo "$ep $issue" >> tiktok_queue.txt && git add tiktok_queue.txt   # tiktok-retry.yml picks it up
  fi
  git commit -q -m "Published $ep (issue #$issue)" && git push -q origin HEAD:main
fi
exit $status
