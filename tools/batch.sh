#!/usr/bin/env bash
# Batch helpers for the daily choice of episodes. Needs GH_TOKEN (contents, issues, actions write) and a
# checkout of main. One approval issue holds a batch: <!-- batch:ep05,ep06,ep07 -->.
#
#   tools/batch.sh open ep05 ep06 ep07   drafts -> episodes/, open the choice issue, start the first render
#   tools/batch.sh requeue ep06          a rewritten draft -> episodes/, update its issue, render it again
#   tools/batch.sh next <issue>          render the next episode of the batch that is not in done.txt,
#                                        or, when all are done, ask Jeremy to choose
#   tools/batch.sh archive ep05 ep07     keep rendered, unposted episodes for later (archive.txt + archive issue)
#   tools/batch.sh archive               only refresh the archive issue
set -euo pipefail
cmd="$1"; shift
git config user.name "brickhollow-bot"
git config user.email "brickhollow-bot@users.noreply.github.com"

labels() {
  for l in "freigabe:0e8a16" "rendern:1d76db" "video:5319e7" "veroeffentlicht:0e8a16" "verworfen:cccccc" "ueberarbeiten:d93f0b"; do
    gh label create "${l%%:*}" --color "${l##*:}" 2>/dev/null || true
  done
}

promote() {  # episodes/drafts/epXX.json -> episodes/epXX.json without review-only fields
  for ep in "$@"; do
    python3 - "$ep" <<'PY'
import json, sys
ep = sys.argv[1]
d = json.load(open(f"episodes/drafts/{ep}.json"))
for k in ("review_warnings", "sound_notes"):
    d.pop(k, None)
json.dump(d, open(f"episodes/{ep}.json", "w"), ensure_ascii=False, indent=1)
PY
    git rm -q "episodes/drafts/$ep.json"
    git add "episodes/$ep.json"
    sed -i "/^$ep\$/d" done.txt 2>/dev/null || true
  done
  git add done.txt 2>/dev/null || true
}

push() {
  git commit -q -m "$1" || true
  git pull -q --rebase origin main && git push -q origin HEAD:main
}

issue_of() {  # open issue whose batch contains $1
  gh issue list --label freigabe --state open --json number,body \
    --jq ".[] | select(.body | test(\"batch:[^ ]*\\\\b$1\\\\b\")) | .number" | head -n1
}

batch_of() {  # episode ids of issue $1, space separated
  gh issue view "$1" --json body --jq .body | grep -o 'batch:[a-z0-9,]*' | head -n1 | cut -d: -f2 | tr ',' ' '
}

body() {  # rebuild the issue body for the given episodes
  trends=""; [ -f data/trends/latest.json ] && trends="--trends data/trends/latest.json"
  python3 -m agents.review --batch "$@" $trends > /tmp/body.md
}

case "$cmd" in
  open)
    labels
    promote "$@"
    push "Render batch $* for the daily choice"
    body "$@"
    url=$(gh issue create --title "Auswahl $(TZ=Europe/Zurich date +%d.%m.): $# Folgen" --body-file /tmp/body.md \
            --label freigabe --label rendern ${APPROVER:+--assignee "$APPROVER"})
    "$0" next "${url##*/}"
    ;;
  requeue)
    ep="$1"; issue=$(issue_of "$ep")
    promote "$ep"
    push "Render $ep again after rewrite"
    [ -z "$issue" ] && exit 0
    # shellcheck disable=SC2046
    body $(batch_of "$issue")
    gh issue edit "$issue" --body-file /tmp/body.md --remove-label ueberarbeiten --remove-label video --add-label rendern
    gh issue comment "$issue" --body "✍️ $ep ist neu geschrieben (Skript oben im Issue) und wird jetzt neu gerendert."
    "$0" next "$issue"
    ;;
  next)
    issue="$1"
    git pull -q origin main
    # other unfinished renders (this may run inside the render that just finished, see render-done.yml)
    running=$(gh run list --workflow episode.yml --json databaseId,status \
                --jq "[.[] | select(.status != \"completed\" and .databaseId != ${GITHUB_RUN_ID:-0})] | length")
    if [ "$running" != "0" ]; then echo "a render is running; render-done.yml continues the queue"; exit 0; fi
    n=0
    for ep in $(batch_of "$issue"); do
      n=$((n + 1))
      if ! grep -qx "$ep" done.txt 2>/dev/null; then
        gh workflow run episode.yml --ref main -f episode="$ep" -f upload=false
        echo "rendering $ep (option $n)"; exit 0
      fi
    done
    gh issue edit "$issue" --remove-label rendern --add-label video
    gh issue comment "$issue" --body "$(printf '✅ **Alle Videos sind fertig.** Wähle eins:\n\n- `/ok 1`, `/ok 2` oder `/ok 3` – diese Folge sofort auf allen Plattformen posten (die anderen kommen ins Archiv)\n- `/nochmal 2 <was anders sein soll>` – Folge 2 neu schreiben und neu rendern\n- `/stop` – keine posten, alle ins Archiv, heute Abend kommen neue')"
    # another batch may be waiting behind this one (its first render was skipped while this one rendered)
    other=$(gh issue list --label rendern --state open --json number --jq "[.[].number | select(. != $issue)] | min // empty")
    if [ -n "$other" ]; then "$0" next "$other"; fi
    # another choice may be waiting for this render slot (e.g. a second batch pushed the same evening)
    other=$(gh issue list --label rendern --state open --json number --jq "[.[] | select(.number != $issue)] | sort_by(.number) | .[0].number // empty")
    if [ -n "$other" ]; then "$0" next "$other"; fi
    ;;
  archive)
    labels; gh label create archiv --color 0052cc 2>/dev/null || true
    git pull -q origin main
    touch archive.txt published.txt
    for ep in "$@"; do
      grep -qx "$ep" done.txt 2>/dev/null && ! grep -qx "$ep" archive.txt && echo "$ep" >> archive.txt
    done
    git add archive.txt && push "Archive $*"
    repo="${GITHUB_REPOSITORY:-jeremy-ruiz/YT-Shorts}"
    {
      echo "Fertige Folgen, die noch nicht gepostet wurden. Zum Posten hier kommentieren: \`/post ep05\`"
      echo
      for ep in $(grep -vxFf published.txt archive.txt || true); do
        title=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['title'])" "episodes/$ep.json" 2>/dev/null || echo "?")
        echo "- **$ep**: $title – [Video](https://github.com/$repo/raw/renders/renders/$ep.mp4)"
      done
    } > /tmp/archive.md
    issue=$(gh issue list --label archiv --state open --json number --jq '.[0].number // empty')
    if [ -n "$issue" ]; then gh issue edit "$issue" --body-file /tmp/archive.md
    else gh issue create --title "📦 Archiv: fertige, nicht gepostete Folgen" --body-file /tmp/archive.md --label archiv; fi
    ;;
  *) echo "unknown command $cmd" >&2; exit 2 ;;
esac
