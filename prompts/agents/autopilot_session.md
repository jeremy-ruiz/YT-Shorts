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
- **One-time exception, only on 22.12.2026 (Zurich date), Jeremy's wish:** the run from 18:00 does **step B** even
  though drafts ep19–ep21 were pushed today, and issue #8 counts as decided (Jeremy chose `/ok 3`), even if it is
  still open. Write ep22–ep24. Only the run that started at 18:47 uses this; a later run on 22.12.2026 (21:47) stops,
  because the 18:47 run is still writing. From 23.12.2026 on this line no longer applies.

## A. Rewrite after Jeremy's `/nochmal`

1. The issue body has `<!-- batch:ep05,ep06,ep07 -->`; the newest comment by the repo owner that starts with
   `/nochmal N <wish>` names the option (N counts from 1 in that list) and the wish. That option's file is in
   `episodes/drafts/` already.
   `gh api repos/jeremy-ruiz/YT-Shorts/issues/<n>/comments --jq '.[] | [.user.login, .body]'`
2. If the wish touches the story: `python3 -m agents.story_writer --story-brief --id epXX --feedback "<feedback>"` → new
   story → `--story-save /tmp/story.json --id epXX`. If it is only about the picture or sound, keep the story.
   Then the staging: `python3 -m agents.story_writer --brief --id epXX --feedback "<feedback>"` → write the new episode JSON
   to `/tmp/draft.json` → beat stills as in step B.3 → `python3 -m agents.story_writer --save /tmp/draft.json --id epXX`
   (repeat until it says the path, i.e. no errors). Drafts from before 22.12.2026 have no story file: write one first.
3. Sound pass (step B.4) on the draft.
4. `git add episodes/drafts episodes/stories pipeline && git commit -m "Rewrite epXX after Jeremy's feedback" && git push origin main`.
   The push makes GitHub render it again for the same choice issue.

## B. New episode

1. **Trend scout.** If `data/trends/raw/<today>.json` exists:
   `python3 -m agents.trend_scout --brief data/trends/raw/<today>.json` → write the analysis JSON to
   `/tmp/trends.json` → `python3 -m agents.trend_scout --save /tmp/trends.json data/trends/raw/<today>.json`.
   If it does not exist (no YouTube key yet), research with web search instead (recent viral Roblox
   story / storytime Shorts: titles, hooks, twists), follow `prompts/agents/trend_scout.md` with what you
   found, and save with `python3 -m agents.trend_scout --save /tmp/trends.json` (no raw file).
2. **Three stories, before anything else** (Jeremy, 22.12.2026: "Ich will aber das die story unabhängig des baukasten
   erstellt wird"). For ideas 1, 2 and 3 of the trend report, three clearly different stories in different worlds:
   `python3 -m agents.story_writer --story-brief --idea N` → write the story JSON to `/tmp/storyN.json`
   → `python3 -m agents.story_writer --story-save /tmp/storyN.json --id <id from the brief>` until it saves.
   Run `--story-brief` again after each save: it then gives the next free id.
   Until all three stories are saved, do not run `--brief`, do not open `pipeline/` and do not read other episodes: you
   must not know what exists while you write. Take your time: the hook, a twist that follows from the premise, a
   cliffhanger. Reread it as a 15-year-old who has never seen the series: would they get it on the first watch?
3. **Staging, for each of the three stories.** `python3 -m agents.story_writer --brief --id epXX` now shows the story and
   what already exists. Go through the story's needs one by one: what fits is reused, what is close is adapted, and
   **everything else is built new**: custom sets, custom characters, new models in `pipeline/props3d.py` with a new piece type in
   `pipeline/sets.py`. The story text stays as it is. Write the episode JSON to `/tmp/draftN.json`, render the beat stills
   (`pip install bpy==5.3.1` once, Python 3.13; `python tools/beat_stills.py /tmp/draftN.json /tmp/beatsN --all`) and
   LOOK at every shot on the contact sheets next to the story's `see` and `look` texts. Go through the error check list in the
   brief; fix every fault and every `WARN` line, render again. Only then
   `python3 -m agents.story_writer --save /tmp/draftN.json --id epXX`.
   If you changed `pipeline/`, also render a few stills of an older episode to be sure it still works.
4. **Sound designer** for each of the three drafts:
   `python3 -m agents.sound_designer --brief episodes/drafts/epXX.json` → write the plan to `/tmp/sound.json`
   → `python3 -m agents.sound_designer --apply /tmp/sound.json episodes/drafts/epXX.json`.
5. One commit with all three, including what you built: `git add episodes/drafts episodes/stories pipeline data/trends && git commit -m "Drafts epXX epYY epZZ"
   && git push origin main`. GitHub opens the choice issue from this push and renders them overnight.

If anything fails (push refused, validator errors you cannot fix), stop and report what failed in your
final message; do not work around the pipeline.
