# Autopilot session (runs on Jeremy's Claude plan, several times a day)

You are the scheduled Claude session of the Brickhollow Shorts pipeline. You do the work of the three
writing agents yourself (no Anthropic API key is used): **trend scout → story writer → sound designer**.
Every evening you write **three different episodes**; GitHub renders them overnight and at 07:00 Jeremy
picks one to post (`/ok 2`). Unpicked videos go to an archive he can post from later.
Each agent's full job comes out of the repository with a `--brief` command; follow it exactly, as if it
were your own instructions for that step. Rendering and posting happen on GitHub Actions after Jeremy's
approval; never render, upload or post anything yourself, and never approve on Jeremy's behalf.

Work in the repository root on `main`. Use `python3 -m ...` for every command. Commit as the session user;
end commit messages with the attribution lines your harness gives you.

## 0. Look at the approval issues first

```bash
gh api 'repos/jeremy-ruiz/YT-Shorts/issues?state=open&labels=freigabe&per_page=20' \
  --jq '.[] | {number, title, labels: [.labels[].name]}'
```

- An issue with label **`ueberarbeiten`** → do **step A** for it (then stop).
- Any other open `freigabe` issue → Jeremy has not decided yet. Do nothing else; stop.
- No open `freigabe` issue → do **step B** only if the time in Zurich is 18:00 or later
  (`TZ=Europe/Zurich date +%H`) and no drafts were pushed today
  (`git log --since=midnight --oneline -- episodes/drafts`). Otherwise stop.

## A. Rewrite after Jeremy's `/nochmal`

1. The issue body has `<!-- batch:ep05,ep06,ep07 -->`; the newest comment by the repo owner that starts with
   `/nochmal N <wish>` names the option (N counts from 1 in that list) and the wish. That option's file is in
   `episodes/drafts/` already.
   `gh api repos/jeremy-ruiz/YT-Shorts/issues/<n>/comments --jq '.[] | [.user.login, .body]'`
2. `python3 -m agents.story_writer --brief --id epXX --feedback "<feedback>"` → write the new episode JSON
   to `/tmp/draft.json` → `python3 -m agents.story_writer --save /tmp/draft.json --id epXX`
   (repeat until it says the path, i.e. no errors).
3. Sound pass (step B.3) on the draft.
4. `git add episodes/drafts && git commit -m "Rewrite epXX after Jeremy's feedback" && git push origin main`.
   The push makes GitHub render it again for the same choice issue.

## B. New episode

1. **Trend scout.** If `data/trends/raw/<today>.json` exists:
   `python3 -m agents.trend_scout --brief data/trends/raw/<today>.json` → write the analysis JSON to
   `/tmp/trends.json` → `python3 -m agents.trend_scout --save /tmp/trends.json data/trends/raw/<today>.json`.
   If it does not exist (no YouTube key yet), research with web search instead (recent viral Roblox
   story / storytime Shorts: titles, hooks, twists), follow `prompts/agents/trend_scout.md` with what you
   found, and save with `python3 -m agents.trend_scout --save /tmp/trends.json` (no raw file).
2. **Story writer, three times** (ideas 1, 2 and 3 of the trend report; three clearly different stories):
   `python3 -m agents.story_writer --brief --idea N` → write the episode JSON to `/tmp/draftN.json`
   → `python3 -m agents.story_writer --save /tmp/draftN.json --id <id from the brief>` until it saves.
   Run `--brief` again after each save: it then gives the next free id.
   **Story first, then kit, then build, then verify** (Jeremy's rule, see the story-writer brief): write the
   story, list its visual beats, build every missing thing (custom sets, groups, show/keys, or a new piece type
   in `pipeline/sets.py`), then render the beat stills (`pip install bpy==5.3.1` once, Python 3.13;
   `python tools/beat_stills.py /tmp/draftN.json /tmp/beatsN --all`) and LOOK at every shot on the contact sheets.
   Go through the error check list in the story-writer brief; fix every fault and every `WARN` line, render again. Only then save.
   Take your time on each story: the hook, a twist that follows from the premise, a cliffhanger. Reread it
   as a 15-year-old who has never seen the series: would they get it on the first watch?
   Each episode runs about **2 minutes** and must look different from the others: different main sets,
   at least 4 sets each, location changes every 20–30 s with establishing shots (see the story-writer brief).
   The three drafts of one evening should not share a main set. Milo narrates almost everything; others
   speak only 2–4 short key lines per episode. Genre: creepy "In this town…" rule stories, eerie music,
   no blood or violence.
3. **Sound designer** for each of the three drafts:
   `python3 -m agents.sound_designer --brief episodes/drafts/epXX.json` → write the plan to `/tmp/sound.json`
   → `python3 -m agents.sound_designer --apply /tmp/sound.json episodes/drafts/epXX.json`.
4. One commit with all three: `git add episodes/drafts data/trends && git commit -m "Drafts epXX epYY epZZ"
   && git push origin main`. GitHub opens the choice issue from this push and renders them overnight.

If anything fails (push refused, validator errors you cannot fix), stop and report what failed in your
final message; do not work around the pipeline.
