# Brickhollow Shorts

Automated pipeline for the original animated story series **Brickhollow**: blocky 3D characters,
one strange town rule per episode, English voices, burned-in captions, upload to YouTube.
Everything runs on free tools.

| Step | Tool | File |
| --- | --- | --- |
| Story | Episode JSON (written by Claude) | `episodes/epXX.json` |
| Voices | Milo: [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) "Aiden" (Apache-2.0), others: Chatterbox (MIT) | `pipeline/narration.py`, `pipeline/tts.py` |
| 3D scene + render | Blender (`bpy`), Cycles on CPU | `pipeline/characters.py`, `pipeline/sets.py`, `pipeline/render.py` |
| Captions, music, encode | FFmpeg + libass | `pipeline/assemble.py` |
| Upload | YouTube Data API v3 | `pipeline/upload.py` |
| Sound effects + music | synthesized with numpy (license-free) | `pipeline/sfx.py` |
| Phone overlays | Pillow | `pipeline/overlays.py` |
| Automation | GitHub Actions, daily, 12 parallel render jobs | `.github/workflows/episode.yml` |

## Agents (daily autopilot)

Each area has its own specialised agent with its own prompt in `prompts/agents/`:

| Agent | What it does | Code |
| --- | --- | --- |
| Trend scout | Finds the fastest-growing Roblox story Shorts of the last 7 days (YouTube Data API) and has Claude explain why they work | `agents/trend_scout.py` |
| Story writer | Step 1 writes the story without knowing what exists in the kit; step 2 compares it with the kit, reuses what fits and builds the rest | `agents/story_writer.py`, `agents/validator.py` |
| Sound designer | Picks the music, where it stops, sound effects and voice emotion per line | `agents/sound_designer.py` |
| Render | Voice (Qwen3-TTS, Chatterbox), 3D render, captions, mix | `.github/workflows/episode.yml` (unchanged) |
| Publishers | One per platform: YouTube, Instagram Reels, Facebook Reels, TikTok; Snapchat stays manual | `agents/publish/` |

Flow: `daily.yml` collects trend data → a scheduled Claude session on Jeremy's plan does the three writing agents' work (`prompts/agents/autopilot_session.md`) and pushes 3 drafts in the evening → `draft-issue.yml` opens the choice issue and `episode.yml` renders them one after the other overnight (`tools/batch.sh`) → `render-done.yml` posts each video in the issue → in the morning `/ok N` → `approve.yml` publishes option N everywhere; the others go to the archive issue (`/post epXX` there). With `ANTHROPIC_API_KEY` set, `daily.yml` runs the agents over the API instead of the Claude session.
Setup of all accounts and keys (German): [SETUP.md](SETUP.md).

## Run locally

```bash
pip install -r requirements.txt
mkdir -p models && cd models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd ..
python pipeline/tts.py episodes/ep01.json build/ep01
BH_SAMPLES=12 BH_RES=75 python pipeline/render.py episodes/ep01.json build/ep01/timing.json build/ep01/frames
python pipeline/assemble.py build/ep01 episodes/ep01.json
```

Quick look at a few frames instead of the whole render:
`python pipeline/render.py episodes/ep01.json build/ep01/timing.json build/ep01/stills --stills=40,200,400`

## Episode format

Each line is one spoken line (or a silent beat with `"speaker": null, "duration"`). Its `shots` split the line's time by `weight`. `"interrupt": true` lets a line cut into the previous one. CAPS words are emphasised in the captions. Shots can carry `set`, `overlay` (notification/chat), `sfx` ([[name, offset]]), `props`, `"music": "stop"` and `"end": "black"`. Writing rules: `prompts/director.md` and `prompts/dialogue.md`.

```json
{"speaker": "Milo", "text": "Rook! Did you take my bike?",
 "camera": "close:Milo",
 "actors": {"Milo": {"x": -2.5, "action": "point", "face": "right"},
            "Rook": {"x": 2.5, "action": "idle", "face": "left"}}}
```

- `speaker`: Narrator, Milo, Juno, Bix, Rook, Mayor
- `camera`: `wide`, `two`, `close:<Name>`, `high`, `tower`
- `action`: idle, talk, walk, run, shock, wave, point, sad, laugh, think (`walk`/`run` use `to` as the end x)
- `face`: front, left, right, full_left, full_right, away
- Episode-level: `set` (town, park), `time` (day, sunset, night), `no_shadow` (list of names)

## YouTube setup (once)

1. Google Cloud Console: new project, enable **YouTube Data API v3**, OAuth client type **Desktop app**,
   download as `pipeline/client_secret.json`.
2. `pip install google-auth-oauthlib && cd pipeline && python get_token.py`
3. Add the three printed values as repository secrets `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.

Without these secrets the workflow still renders and keeps the video as a downloadable artifact.
Uploads are **private** until you publish them in YouTube Studio (set repository variable `YT_PRIVACY=public` to skip review).

`channel.json` sets `made_for_kids` (false: the target audience is 13–20). It must match the real audience: YouTube requires an honest setting. Episodes follow `prompts/director.md`.
