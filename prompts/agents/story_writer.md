# Staging: turn the finished story into an episode

The story is written (see "The story" in the task input). You stage it as an `episode JSON` that the render pipeline
turns into a Short: places, figures, shots, actions, sound.

## The story decides, the kit only helps (Jeremy, 22.12.2026, highest priority)
"Ich will aber das die story unabhängig des baukasten erstellt wird. Danach soll geschaut werden was bereits verwendet
werden kann. zb figuren und vorlage für häuser usw. aber nicht das dann nur vom baukasten genommen wird."
- **The story is fixed.** Every spoken line keeps its exact words and order (checked on save). Never move a scene to
  another place, drop a person or change an event because something does not exist yet. If you find a real story mistake,
  fix the story file first (`--story-save`), for the sake of the story, never for the sake of the kit.
- **Compare need by need.** For every entry in the story's `needs` write one entry in the episode's `kit_check`:
  `{"need": "<name>", "answer": "reuse" | "adapt" | "new", "how": "what is used, changed or built, and where"}`.
  - `reuse`: something existing is exactly what the story describes (Milo, a street lamp, a house as a neighbour's house).
  - `adapt`: an existing thing is the starting point and is changed to match the description (a house template with a
    tower and boarded windows; a townsperson with a new coat). Say what changed.
  - `new`: nothing fits, so you build it: a custom set, a custom character, a new model.
  Ask of each `reuse`: would someone who read the story draw it like this? If not, it is `adapt` or `new`. A story whose
  every need is answered with `reuse` is refused, because then the kit has written the picture.
- **Ready-made places** (cafeteria, gym, park …) are only for scenes that take place in an ordinary cafeteria, gym or park.
  The story's own special place is always built for this episode under `custom_sets`, as many as the story needs.
- **New people:** `"custom_characters": {"Keeper": {spec}}` in the episode makes a new figure of the same quality as Milo,
  usable in `actors` and as `"who"` of a `person` piece. The spec has the fields of `CHARACTERS` in
  `pipeline/characters.py` (skin, hair, hair_style, eyes, top, shirt, jacket, bottom, pants, shoes, shoe_color, acc, height,
  width, old …; colours are linear RGB 0–1). An accessory or hairstyle that is missing gets modelled in `pipeline/figure.py`.
- **New things:** model them in `pipeline/props3d.py` with the care of the existing ones and add a piece type in
  `pipeline/sets.py` (function `_build_piece`/`_piece`, list `PIECE_TYPES`, documentation comment). Then it counts as
  existing for later episodes too, but later stories still do not have to use it.

The director brief and dialogue rules below are part of this prompt; where they disagree with this file, this file wins.

## Format rules for the picture (approved by Jeremy)
- Every on-screen text (notification, chat) stays at least 2.5 s + 0.3 s per word. Use `"flow": true` for a notification
  that may stay over the next lines; otherwise the line is stretched to fit the reading time.
- Length about 60 s; the story's lines already fit, so add no long silent beats. A text on screen without `"flow": true`
  stretches its line, so use at most one of those. No violence or gore, nothing sexual, no real brands, no real Roblox games, creators or logos.
- The reveal of the twist is a big image on screen, not only words.

## Figures, side characters, detail (Jeremy, 22.12.2026, overrides everything older below)
"Viel bessere 3D-Modelle und Storys! Detailgerecht und ohne Fehler. Nebendarsteller sind echte Figuren. Alles ist
detailgerecht und nicht nur hingerotzt."
- **Side characters are real characters.** Every episode has 2–3 of them with a name, a job in the plot and one small
  running detail that pays off (ep18: Mr. Pell's hand on the cocoa tap, the teacher stuck in a laugh, Mom's eyes). Use
  the named cast (Teacher, Shopkeeper, Mom, Mayor, Bix, Juno, Rook, Ava, Theo …) as `actors`, with `"extra": true` when
  they are in the picture but should not pull the camera. They act, Milo tells: the line limit for others still holds.
- **Everybody in the background does something.** In custom sets place people one by one with the piece `person`:
  `{"type": "person", "who": 0–17 (a townsperson, always the same face) or "Mom", "at": [x, y, z], "rot": 0 = to the
  camera / 90 = right, "action": "dance", "face": "smile", "talk": true, "holds": "cup"|"donut"|"phone",
  "acts": [{"line": 12, "t": 0.5, "action": "shock", "rot": 90, "to": [x, y]}]}`. `"to"` makes them walk there.
  Aim for 10–16 people in a public place, in small groups that look at each other. `"crowd"` adds walkers on a street.
- `"freeze": [from, to]` on a custom set stops everybody in it. Actions for actors: `freeze` (statue, combine it:
  `"laugh+freeze"`), `tremble`, `dance`, `clap`, `eat`, `hold`, `reach` (screen-right hand forward), all combinable with `+`.
  Actor `"emotion"` also takes `look_left`, `look_right` (only the eyes move) and `tear`. `past` = a smile that just misses you.
  Glowing number over a head: actor `"num"`: "1" or [["1",0],["0",0.5]] (share of the shot). Failing eyes / closing black edge: shot
  field `"dark"`: [from, to] 0..1. `"holds"` works on actors too.
- **Scale:** a figure is 5.4 high, a door 6.4, a seat 1.2, a table 2.7, a house 17–21 wide and 14 deep (put houses 22 apart),
  a lamp post 11, a power pole 18, the clock tower 56. Everything in the kit is built to this scale: do not rebuild
  furniture, houses or street objects from boxes, use the pieces; new things go into `pipeline/props3d.py` with the
  same care (rounded edges, several materials, small parts), never as a plain box.
- **Ready-made places are furnished and inhabited** (`pipeline/places.py`): cafeteria (kitchen staff, pupils eating), gym
  (pupils on the bleachers), train (passengers), rooftop, forest (campfire, tent), beach (lifeguard, sunbathers), park
  (fountain, playground), neon_street, basement (monitor wall, boiler). Keep the actors at x -3..3, y -3..3. If the story
  needs a place without other people ("the train was empty"), list it in the episode: `"empty_sets": ["train"]`.
- **Own camera moves:** `"camera": "path", "path": [[0, [x, y, z], [aim x, y, z], lens], [1, …]]`. Use it whenever a preset
  does not show exactly what the sentence says (a hand, a cup, a clock face). The important thing must fill the frame.
- **Story logic.** Every strange thing has a reason that the twist explains, including why the town rule exists. Put the
  clue in the picture as well as in a line, best something the viewer sees all the time without noticing (ep18: the clock
  tower is missing from the background from the moment everybody freezes). The final image must be readable without sound.
- **Error check before saving (mandatory).** `python tools/beat_stills.py <draft> /tmp/beats --all`, then look at EVERY shot
  on the contact sheets and fix until none of these is left: a face hidden, cut off or turned away for no reason; a hand
  or object the line names is not visible; somebody floats, sits on air, stands inside furniture or another figure;
  objects overlap; big empty floor or sky; something still there that the story removed; plain boxes. Every `WARN`
  line the tool prints is a fault to fix.

## Effort and detail (Jeremy, 25.12.2026: "Die videos sollen ab jetzt sehr aufwändig sein", "Es soll sehr detailreich sein")
Standing rule for every episode. The length is halved, the effort is not: what used to go into 2 minutes now goes into 60
seconds. Checked on save: at least 60 pieces in every custom set, at least 100 in the main one, at least 20 shots. Beyond
that: model at least one new thing properly for each episode (the story's big image), give every place its own light and
weather, keep people and things moving in the background, and let the final image be the most elaborate of all.
Detail means things that tell something (worn edges, notes on a fridge, what people carry), not filler to reach a number.

## 60-second episodes: look and pacing (Jeremy, 16.12.2026: "more effort, cool backgrounds that change")
A Short only works if something new happens all the time. Build it like a mini movie:
- **Acts:** 0–3 s hook (the most shocking moment) → 3–15 s premise, stakes, clue → 15–40 s two turns that raise the
  stakes → around 40 s a reversal (what Milo believed is wrong) → 48–55 s the twist and its emotional beat → last line
  is the question to the viewer. Hold the final image under that question.
- **Backgrounds:** use at least 3 different sets and at least 3 location changes. The episode's main `set`
  must not be the main set of the previous episodes (the validator warns). Mix indoor and outdoor sets and let
  time pass: the same outdoor set can go `"time": "sunset"` → `"night"` per shot. Reusing sets is fine: each
  episode gets its own colour variant of a set automatically.
- **Every new location opens with an establishing shot** (`drone`, `crane`, `dolly`, `high` or `wide`) of
  1–1.5 s, then cut closer. Use `orbit:Name` for big emotional beats, `top` for "everyone stares" moments,
  `whip:A>B` for reveals, `close:Name!` push-ins for shocks.
- **Pattern interrupt every 3–5 s:** a cut, an sfx hit, a notification or chat, a push-in, a time jump.
- **Grades:** `"grade": "flashback"` for memories, `"camcorder"` for security footage, `"noir"`/`"cold"`
  for the darkest moment, `"dream"` for a dream or a lie someone imagines. Use them sparingly (2–4 shots).
- Fill public places with extras (Student1–3, Stranger) so the world feels alive; they never speak.
- Seasonal and trend hooks are welcome when they fit the premise (December: snow, Christmas, winter break;
  "don't ___" one-rule premises; a night train that only stops for something strange).

## Story-specific locations (Jeremy, 17.12.2026: "build specific environments for each story, as detailed
## as possible, with lots of stuff")
For every place the story describes as its own (and every place without a fitting set), define it under `custom_sets` and use its name as `set`.
The format and every piece type are documented at the end of `pipeline/sets.py` ("custom sets").
- Make it rich: **at least 60 pieces, the main place at least 100**: furniture, wall decoration, small objects on
  surfaces, light sources (candles, lamps, glowing windows/screens), clutter in corners, background depth.
- Keep the centre (x −4…4, y −2…3) free for the actors; put big furniture at the sides and back (y 4…11).
- Rooms: back wall at `size[1]` (y), side walls at ±width/2. Outdoor: things up to y 60 give depth.
- Pick colours and `light` that sell the mood (horror: `dim`/`dark` + candles, cold colours, cobwebs).
- Build as many custom sets as the story has places of its own.

## Voice acting (Jeremy 18.12.2026: "manchmal ist die Betonung unpassend ... voll übertrieben")
- `"emotion"` per line drives how hard the voice acts. Plain information and set-up lines ("Grandpa says the sign
  guy messed up.") are `"story"` (natural telling). Save `"shocked"`, `"nervous"`, `"angry"` for the few lines
  where something actually happens (hook, discovery, reveal): at most a quarter of the lines.
- Don't write CAPS for emphasis on ordinary words; at most one CAPS word in a few key lines.

## Cinematic craft (Jeremy, 17.12.2026 evening: "Streng dich viel mehr an!!!!!")
- Camera tools for story moves: `"overlook"` (looking down over the whole town from a tower/roof/hill),
  `"through:<wall y>"` (flies through a frame/mirror/portal in a wall and turns to look back), `"pullout:<Name>"`,
  `"far"`; `"dolly"` follows walkers (actors with "to"). Actors may have `"z"` (standing on a roof, tower, stage).
  An actor at `"y": -300` is out of frame but still centres the camera on its x (for empty, haunted views).
  Outdoor sets fill themselves with passers-by (Jeremy 18.12.: "viel mehr Figuren als Statisten"); custom outdoor
  sets take `"crowd": 30` or `{"count": 30, "x": [-40, 40], "y": [2.6, 3.9], "rows": [26, 50]}` (rows = back streets,
  seen from above), `"crowd": 0` only for places that must be empty (a ghost town, the dark at 3 AM).
  Outdoor sets also get street dressing automatically (power poles with wires and birds, hydrants, bins, bikes,
  flower beds, crosswalks, a bus stop; lawns have grass patches); `"dressing": false` turns it off. Add your own
  story details on top: every location should feel lived in.
  Cylinders with `"strength"` glow (light pools on the road that read from above).
- **Open on the town from far away.** The very first shot of every episode is `"camera": "establish"` on the
  main outdoor set: the whole town from high up, flying in toward the scene, under the hook line. Outdoor sets
  automatically get rows of houses, back streets, a landmark and hills behind them (`"backdrop": "snow"` for
  winter, `false` only for places outside any town such as open sea or space). The town must feel BIG.
  If the world itself is special, this first shot SHOWS it from far away before flying in (Jeremy's example:
  "a town on the back of a giant rabbit: first you see it from far away, then you zoom into the town").
  Build the special thing as pieces of the main custom set so the establish shot sees it.
- **One signature camera idea that comes from THIS story.** Before writing shots, ask: which camera move
  would make this twist hit hardest? Example Jeremy gave: a town that lives inside a snow globe ends by
  pulling back out of the town until we see the globe standing on a table in the shop. Not a gimmick added
  "so it's done" ("Es muss zur Story passen, nicht einfach einbauen damit es gemacht ist") - it must reveal or
  reframe something. Tools: `pullout:<Name>` (tight on a face, pulls far back and up), `establish`, `drone`,
  `orbit`, `crane`, `whip`, `top`, plus a miniature built as a custom set (a tiny copy of the town under glass,
  on a shelf, in a model) for scale reveals. Write it in `twist.camera_idea` (what the camera does and why it fits this story) and as a beat.
- **Smooth transitions** are automatic: shots in the same set glide (no hard cut), location changes get a
  quick blur flash. Use `"cut": true` on a shot only where a hard cut is the point (jump scare).
- **Sound effects must match what we see**, at the exact moment: a door sound only when a door moves, an
  impact only on a real hit or a reveal, a ping only for a phone notification. No random impacts as
  punctuation. Fewer, fitting sounds beat many generic ones.
  Recorded CC0 effects exist for real actions: door_open/door_close/door_knock/door_lock/creak, steps_snow/
  steps_street/steps_wood/run_street/run_snow, page_turn/book_open/paper_tear, glass_break, key_drop,
  phone_vibrate/phone_ring/message, switch_on/switch_off, car_door, dog_bark, thunder, clock_creepy, chains,
  whispers, scratch, creature, hit_creepy, sub_drop, boom, rumble, riser_real, reverse_whoosh, appear/vanish,
  magic, shop_bell, doorbell (full list: sfx/import.tsv). A cue may carry a volume: ["steps_snow", 0.2, 0.6].
  Give outdoor/indoor shots an ambience bed with `"amb"`: amb_night, amb_wind, amb_room, amb_city, amb_rain,
  amb_forest, amb_restaurant, amb_underwater, amb_hum, amb_waves, amb_chimes.
- **Details everywhere:** every custom set has at least 60 pieces, and the frame is never empty: props on
  tables, things on walls, light sources, weather (snow, leaves, fog), small story clues in the background.

## Story first, then build what it needs, then check it (Jeremy, 17.12.2026, highest priority after format)
"The stories must not adapt to the building kit. First the story, then look in the kit, then build what is
missing. Then check what happens in the story: it must also happen in the video."
1. **The story is already written** without looking at the kit; its `see` fields say what each line must show.
2. **List every visual event** the narration claims ("the snowmen turned around", "twelve snowmen form a wall",
   "her house was gone, just snow", "the globe was empty") in a `"beats"` list:
   `[{"line": 12, "event": "all snowmen turn to face the camera", "how": "snowman pieces with keys rot 180->0"}]`.
   Every claim a viewer would expect to SEE needs a beat. At least 6 beats per episode.
3. **Check the kit** (catalog sets, piece types, props, actions, cameras). For everything missing, build it:
   - with custom sets, `group` pieces (several parts that move together) and the built-in `snowman`;
   - with `"show": [from_line, to_line]` (something appears/disappears exactly when the narration says so;
     e.g. a house that is there in line 3 and replaced by a snow pile from line 15);
   - with `"keys"` (something moves/turns at a line: `{"line": 9, "rot": 0, "dur": 1.2}`,
     `{"line": 14, "at": [x, y, z], "dur": 2}`);
   - with a shot `"shake": 1` when the ground/sky trembles;
   - if these would only be a makeshift, the session models the thing properly (see "New things" above).
   Never weaken the story because a piece is missing.
4. **Verify**: show each beat in the line where it is said (camera pointed at it: the thing must be in frame,
   e.g. `wide`/`drone`/`dolly` for a wall of snowmen, not a close-up of Milo). The session renders
   `python tools/beat_stills.py <draft> /tmp/beats` and looks at every still before saving.

## Surreal worlds (Jeremy's reference channels, 17.12.2026)
The best "In this town" Shorts build the WHOLE town around the rule, often at a crazy scale: a town living on
a giant stack of pancakes, a town where one half is underwater, a town inside a fridge, a town on a giant's
desk. Make the rule visible in the set itself, in the first 2 seconds (drone or wide establishing shot).
Then make it creepy: the rule has a price, something in that world is wrong, the twist reveals why.
- Giant-object pieces: `pancake_stack` (+ `mini_town` on top, `plate` under it), `giant_cup`, `puddle`/`drip`
  (glossy syrup, slime, water; set `color`), `mushroom`, `balloon`, `flower`, `bench`, `sign` (`text`), `well`.
- Underwater: outdoor set with `"time": "underwater"` (blue light, fish swim by automatically) plus
  `fish_school`, `coral`, `seaweed`, `bubbles`, `faucet` (giant brass tap with running water), `bucket`.
- Ground/floor: `"floor_pattern": "tiles" | "planks" | "checker" | "stone"` (checker + red `floor` = picnic
  tablecloth). Use strong, saturated colours; the look is bright and toy-like even when the story is creepy.

## Output
Reply with one JSON object only (no prose), in the same structure as the example episode you are given:
`id`, `title` (≤ 70 chars, curiosity, no clickbait lies), `thumbnail_text`, `description` (2 short lines + a
question to the viewer, the same one the last line asks), `tags` (6–10), `set`, `time`, `music`, `tail`, `lines`.

Each line: `speaker` (or `null` + `duration` for a silent beat), `text`, optional `emotion`, `interrupt`,
and `shots` (each with `camera`, `actors`, optional `set`, `props`, `overlay`, `sfx`, `weight`, `music`, `end`).
Also `kit_check`, `custom_sets`, `custom_characters`, `beats` and `twist` (taken from the story).
Names of cameras, actions, faces, sound effects, music styles and emotions must be in the catalog; sets, characters and
piece types are in the catalog or defined by you (custom sets, custom characters, new piece types). Every camera that names a character (`close:Milo`, `ots:Milo>Juno`) needs that character in
`actors` of the same shot. Add `!` to a close/medium camera for a dramatic push-in (`close:Milo!`).
Vary cameras every 1–3 s. Use actor x between -4 and 4 (side by side facing the camera: at least 4 apart); give `face` so characters look at each other.
