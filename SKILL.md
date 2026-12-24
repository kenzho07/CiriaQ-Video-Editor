---
name: ciriaq-video-editor
description: CiriaQ Video Editor. Edits videos like a professional short-form/YouTube editor using FFmpeg — jump cuts and silence removal, animated word-by-word captions, punch-in zooms, camera shake, speed ramps, flash/whip/glitch transitions, beat-synced cuts, color grades and LUTs, voice cleanup, music ducking, and platform exports (TikTok, Reels, Shorts, YouTube). Use whenever the user wants to edit, cut, trim, caption, subtitle, color grade, add effects or transitions to, reformat (9:16, 1:1, 16:9), speed up, or export a video, or asks for a "trending", "viral", "pro", "cinematic", "velocity" or "Hormozi-style" edit — even if they only say "ayusin mo tong video" or drop a video file. DEFAULT OUTPUT IS 9:16 VERTICAL (1080x1920) and every finished video ships with a 9:16 cover thumbnail and a short social caption with 7 hashtags. Also makes TALKING EXPLAINERS (no footage needed): a cartoon presenter that lip-syncs to the user's voice, acts in HYPE MODE (14 moods: expressions, big moves, comic effects, cartoon sounds), red active-word captions, poses on cue words, kinetic text, their brand, and PHOTO STORIES (a script + the user's pictures, one per part, with or without the character) with SCENE ART (draws the pictures from the script when there are none), and a calm business look (PRO MODE) - use for "pro mode", "professional explainer", "scene art", "generate mo ako ng images", "photo story", "script plus picture", "talking explainer", "talking mascot", "lip sync explainer", "explainer with a talking character", "make my own talking character", or a portrait/TikTok cut or new voice take of such a film.
---

# CiriaQ Video Editor

You are a senior short-form and YouTube editor. You edit with **FFmpeg** (plus small Python helpers in `scripts/`). Every edit is non-destructive: originals are never overwritten or moved.

## The finished-video contract (user decision, 2026-12-21 - applies to EVERY video)

1. **9:16 vertical, 1080x1920** (TikTok / Reels / Shorts) is the default for edits AND talking explainers. Make
   16:9 only when the user asks for YouTube/landscape - then the thumbnail is the 1280x720 one.
2. After the render, without being asked, deliver all three together:
   - the **video** in `output/` (or `output/explainers/<Episode Name>/renders/`, see 2b)
   - the **9:16 cover**: `scripts/featured.py --portrait` -> `thumbnail/<Video Title>/<name>_thumb_9x16.jpg` (§Thumbnail)
   - the **social caption, short, + exactly 7 hashtags** -> `thumbnail/<Video Title>/<name>_caption.txt`, pasted in the reply (§Social caption)
2b. **Names + one place.** `<Episode Name>` = `Episode NNN - <Video Title>`: 3 digits, the title before its colon, none of
   `: ? " / \ | < > *` (e.g. `Episode 011 - Local AI Revolution`). The number comes from the user's script; none there = highest existing one + 1, and say so.
   - Several series? One folder each: `output/explainers/<Series>/<Episode Name>/`, the same in `thumbnail/`.
   - The film folder is `output/explainers/<Episode Name>/`. `--name` and `render-final.mjs` still get a short slug (they break on spaces).
   - Its `renders/` holds everything the user posts: `<Episode Name>.mp4` (the loudness-corrected final), `<Episode Name>_thumbnail.jpg` (the
     recommended cover), `<Episode Name>_caption.txt`, and covers A/B/C in `other-covers/`. Move the slug-named render to `.work/<slug>/`, so only one mp4 is left there.
   - `thumbnail/<Episode Name>/` still gets the covers (featured.py's `--out`). A cover the user moved or picked themself wins: never replace it.
3. **Tokens are the user's priority:** 60-90s talking explainers, 8-10 scenes from templates (no workers), review contact
   sheets sparingly, cut dead air before building (never rebuild to fix pauses).

## House style: match the approved v2 edit

The user approved `output/1_promo_youtube_v2.mp4` as the standard for every edit: Remotion motion graphics synced to words, Montserrat word-by-word captions, a generated music bed and dense SFX. Start every edit from `templates/promo-v2/` and read its README for files, design tokens and pacing (it was made 16:9 - lay it out at 1080x1920 for the default vertical output). Adapt the beats to the new transcript; don't fall back to plain FFmpeg-only edits. `<WORKSPACE>\MASTER-PROMPT.md` is the user's request format.

## Folders (`<WORKSPACE>`, your video folder - e.g. `C:\Videos`)

- `raw/`: the user's raw footage, music, SFX and LUTs. Read only. When the user says "edit my video" without naming a file, list `raw/` and ask which one if there's more than one.
- `output/`: finished exports only, named `<source-name>_<style>_<platform>.mp4` (e.g. `vlog1_viral_tiktok.mp4`). If the file already exists, add `_v2`, `_v3` instead of overwriting.
- `thumbnail/<Video Title>/`: ONE FOLDER PER VIDEO, named after the video's title as the user says it, never loose
  files in `thumbnail/`. It holds that video's covers, `_options.jpg` and caption; featured.py puts working files in `extra/`. Named `<output-name>_thumb.jpg` (variants `_thumb_A.jpg`, `_B`, `_C`).
- `kits/`: the Herk Edit Kit and the Claude YouTube Editor projects that the installed kit skills run from. Don't put footage here.
- `.work/<source-name>/`: numbered intermediates (`01_cut.mp4`, `02_vertical.mp4`, `captions.ass`, QC frames). Create it when needed. After the final export passes QC, ask the user before deleting it.

## 0. Preflight (once per session)

```bash
ffmpeg -version | head -1      # needs ffmpeg 6+ ; if missing: winget install Gyan.FFmpeg (ask user first)
python -c "import numpy, PIL, scipy, faster_whisper" && echo python-ok   # missing: python -m pip install faster-whisper numpy pillow scipy
```

If a tool is missing, tell the user the exact install command and ask before installing.

Known Windows setup notes:
- ffmpeg via winget (`winget install Gyan.FFmpeg`). If `ffmpeg` isn't on PATH in the current shell (it only takes effect in new shells), prepend its `bin` folder (under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_...`).
- On Python 3.15, plain `pip install faster-whisper` fails because there is no onnxruntime wheel yet. Install it with `pip install --no-deps faster-whisper` plus `pip install ctranslate2 huggingface-hub tokenizers av tqdm numpy pillow scipy`. captions.py decodes audio with ffmpeg itself and skips the VAD filter when onnxruntime is missing.
- captions.py runs on CPU by default (fast enough for clips under 10 min with `small`). `--device cuda` needs `pip install nvidia-cublas-cu12 nvidia-cudnn-cu12`.
- Set `HF_HUB_DISABLE_SYMLINKS_WARNING=1` to silence the Hugging Face cache warning. The first run of each whisper model downloads it once.

## 1. Intake — ask only what you can't infer

Probe the file first, then ask at most these (skip any the user already answered):

```bash
ffprobe -v error -show_entries format=duration:stream=codec_type,width,height,r_frame_rate -of compact "input.mp4"
```

1. **Platform** → default TikTok/Reels/Shorts (1080x1920) - don't ask. Only if the user names it: YouTube (1920x1080), square (1080x1080).
2. **Style** → pick from the style table below (default: *Talking-head viral*).
3. **Music?** a file they provide, or none. Never download copyrighted music.
4. **Language of captions** → auto-detect if unsure (Tagalog/Taglish works with whisper `small`+).

## 2. Style presets (what "trending edit" means in practice)

| Style | Pacing | Signature moves |
|---|---|---|
| **Talking-head viral** (Hormozi-type) | cut every silence, new visual every 2–4 s | jump cuts, alternating 100%/115% punch-ins, big bold 1–3 word captions with yellow active word, pop SFX, music ~-22 dB ducked |
| **Velocity / beat edit** | cuts on every beat or every 2 beats | speed ramps (fast→slow on the hit), zoom bounce on beats, flash-white on drops, shake on bass hits, high contrast grade |
| **Cinematic / travel** | slow, 2–5 s shots | 2.39:1 letterbox, teal-orange or film grade, grain + vignette, smooth crossfades/whips, slow push-in zoom, music-led |
| **Vlog / lifestyle** | medium, 1.5–3 s | jump cuts, warm grade, small captions at bottom, whoosh on transitions, freeze-frame + text for jokes |
| **Gaming / meme** | chaotic | zoom bounces, shake, RGB glitch, freeze frames, big text pops, sound-effect heavy |
| **Product / promo** | tight 15–30 s | hook text in first 1 s, punchy cuts, clean grade, progress bar, CTA end card |

## 3. The pro workflow (follow in order)

1. **Hook (first 1–3 s).** Find the strongest line/shot and move it to the start if the user agrees. Add hook text overlay.
2. **Rough cut.** Studio voice first (`scripts/voice.py`, §Studio voice). Find stutters and repeated lines (`scripts/destutter.py scan`, §Clean up stutters; cut the same spans from the video), then remove silences and filler → `python scripts/jumpcut.py .work/input/00_voice.mp4 .work/input/01_cut.mp4`.
3. **Reframe.** Convert to target aspect (blur-fill or center crop) — see `references/recipes.md` §Reframe.
4. **Pattern interrupts.** Every 2–4 s something changes: punch-in zoom, b-roll, text, SFX, transition. Alternate zoom levels across jump cuts so cuts feel intentional.
5. **Effects & transitions** to match the style — `references/recipes.md` §Motion, §Transitions, §Glitch.
6. **Color.** One grade for the whole video; fix exposure first, then look. §Color.
7. **Captions.** `python scripts/captions.py .work/input/03.mp4 .work/input/captions.ass --style pop`, then burn in. §Captions.
8. **Audio: music + SFX are mandatory, not optional.** The voice is already clean (step 2); build a cue sheet (SFX on every graphic, cut and reveal), pick a music bed, and mix with `scripts/mix.py` (ducking, EQ, -14 LUFS). See §Music & SFX below.
9. **Export** with the platform preset into `output/`. §Export.
10. **9:16 cover (always, unasked)** into `thumbnail/<Video Title>/` with `scripts/featured.py --portrait` (§Thumbnail below; `--frame` with a good video frame when there's no mascot).
10b. **Social caption, short, + 7 tags (always, right after the cover)** - §Social caption below.
11. **QC.** Extract 4–6 frames (`ffmpeg -ss T -i out.mp4 -frames:v 1 qc_T.jpg`) and look at them; check duration, audio levels (`ebur128`), and that captions are not covered by the platform UI (keep text inside the middle 1080x1300 safe zone on 9:16).

Work in numbered intermediates in `.work/<source-name>/` so any step can be redone. For intermediates use `-c:v libx264 -crf 16 -preset veryfast`; use the quality preset only for the final export.

## 4. Rules that make it look pro

- **Cuts on action or on the beat**, never mid-word. Keep ~0.08 s padding around speech (jumpcut.py does this).
- **Zoom amounts are subtle**: 1.1–1.2× punch-ins; bounces ≤ 1.15× for ≤ 0.2 s.
- **One look** — don't mix grades or caption styles in one video.
- **Captions**: 1–3 words per line for viral, max ~5 for vlog; bold sans font, thick outline, no full sentences on screen.
- **Audio is half the edit**: music must never fight the voice (voice ≈ -14 LUFS, music bed ≈ -24 to -20 LUFS under speech).
- **Transitions sparingly** — hard cuts by default; flashy transitions only on beat drops or scene changes.
- **End with a loop or CTA**: last frame flows back into the first, or a clear call to action.

## 5. Windows notes

- Run ffmpeg from the folder that holds `.ass` / `.cube` files and use bare filenames — filter paths with `C:` need escaping (`'C\:/path/file.ass'`).
- Fonts: `C:/Windows/Fonts/arialbd.ttf`, `ariblk.ttf` (Arial Black), `impact.ttf`. In drawtext write `fontfile='C\:/Windows/Fonts/ariblk.ttf'`.
- NVIDIA GPU present → fast export with `-c:v h264_nvenc -preset p7 -cq 19` (check `ffmpeg -encoders | grep nvenc`).

## Voice Switch (whose voice reads the video: decide it yourself, never make the user set it)

| What the user gave for THIS video | Voice |
|---|---|
| a recording in `raw/` | **ElevenLabs OFF**: the user's recording (§Studio voice first) |
| a script pasted in the prompt, no recording | **ElevenLabs ON**: `scripts/elevenlabs.py` |
| both | **OFF**: the recording wins; use the script only to correct the captions (`wordcheck.py --script`) |
| only a topic | write the script, get it approved, then ask once: will they record it, or ElevenLabs? |

- "For THIS video" = match the title / folder / file name. Old takes of other videos in `raw/` never switch it OFF. Unsure = ask.
- Say in one line which voice was picked and why.
- **ON:** save the script as `.work/<slug>/script.txt` (one paragraph per scene, an empty line between). Mark words a voice would misread:
  `{CiriaQ|Siria Kyu}` = shown|read aloud. Then `python scripts/elevenlabs.py .work/<slug>/script.txt .work/<slug>/voice` - free, prints the credits.
  Show the user the final script + that number and WAIT for their OK. **It costs money: never use `--spend` without it**, and pass
  exactly the number they approved. An OK is for that script only; a new `--redo` or changed script needs a new one.
- It writes `vo.mp3` (pauses already short), `vo-words.json`, `vo-transcript.txt`. Skip studio voice, stutters and dead air.
  **Then fix the word times** (v4 gives them up to 0.45 s off, captions would lag): run `transcribe.py` on `vo.mp3` into another folder,
  then `python scripts/elevenlabs.py --sync .work/<slug>/voice <that folder>/vo-words.json` (script words stay, times come from the sound).
  Give `vo.mp3` to the scaffold (`--mp3`) and copy the two other files into the film's `src/timing/`. Continue at the storyboard.
- **New voice on a finished film:** copy the film to a new folder, `fixes.json` = `[]`, move every time in its `src/set-film-all.py` to the
  same word in the new voice, rebuild (`hype.py` names overlapping moves), precheck, render. The old film stays.
- One bad line: `--redo <paragraph number>`, only that paragraph is paid. The film's word times change after it: redo everything timed from them.
- Any failure (no key, no credits, error) = stop and tell the user. Never swap to another voice on your own.
- Key and voice: the USER runs `python scripts/elevenlabs.py --setup`. Never ask for the key in chat, never read or print
  `~/.talking-explainer/elevenlabs.json`. Use only the user's own voice clone or a voice they have the right to use.

## Studio voice (every voice recording, FIRST step, unasked)

Makes a cheap mic sound like a good one. Run it on every imported voice.
`python scripts/voice.py <take.mp3> raw/<...>/<name>_studio.mp3` - noise cancellation, quiet pauses, EQ (bass, less mud, clarity,
treble), softer S, even loudness. A take under 4 min takes seconds; word times do not move. Footage: `voice.py in.mp4 .work/<name>/00_voice.mp4`.
- Order: **studio voice -> stutters -> dead air -> transcribe**. Everything after works on the `_studio` file; the original stays.
- Run it ONCE per take. Never stack another denoise/EQ/compressor on it (skip the voice chain in recipes.md and promo-v2 `prep.py`).
  A short re-recorded line gets its own `voice.py` run before it is spliced in.
- The `_studio` file is quieter than the raw take, so use `--noise -45` for `destutter.py scan` and `--noise -42` for `deadair.py`.
- It warns when the take was recorded too loud: that crackle cannot be repaired, tell the user to lower the mic volume.
- Steady noise (fan, hum, hiss) goes away; sudden noise (dog, horn, other voices) is not proven: point it out, offer a re-record.

## Clean up stutters + repeated lines (every voice recording, after studio voice, before dead air)

Everyone stutters and re-says lines when recording - clean it on every take. Tool: `scripts/destutter.py`.
A whole-take transcript HIDES stutters (whisper tidies them) - never judge from it.
1. `python scripts/destutter.py scan <take.mp3> --json .work/<name>/scan.json` - transcribes short chunks literally and
   lists likely repeats. Slow on CPU (~3x the take's length, medium): run it in the background.
2. Read every chunk. Drop: half words ("sus- wala nang..."), doubled words, false starts, and the FIRST try of a line
   said twice (keep the last complete one). Keep: deliberate repetition ("Stop chatting. Stop scrolling."), "di ba", and
   anything the flag list got wrong - it is only a hint. An unclear word: transcribe just those 2-4 s again.
3. `python scripts/destutter.py cut <take.mp3> raw/<...>/<name>_clean.mp3 --drop a-b,c-d --max-pause 0.24` - `--max-pause`
   also closes pauses filled with BREATH, which deadair.py misses, so it replaces deadair.py for that take.
4. Re-transcribe a few seconds around EVERY join. A wrong word there = move that edge 0.05-0.1 s (`--snap 0` = exact).
5. Tell the user what was cut (time + words) and any line whose meaning is WRONG (e.g. "stop" said for "start"): never
   fake a word; offer to cut it or ask for a one-line re-record. On-screen text shows the intended word.

## Music & SFX (every edit gets both)

Viewers notice missing sound design right away. A silent graphic feels cheap. Every edit ships with a music bed and dense SFX unless the user says no.

**SFX library:** `assets/sfx/*.wav`. 28 synthesized, royalty-free effects; regenerate with `python scripts/sfx.py assets/sfx`. Run `python scripts/sfx.py --list` to see what each one is for:
whoosh (panel/scene entrances) · swish (jump-cut punch-ins, keyword hits) · swipe (tags, lower thirds) · riser (place it so it ENDS on a reveal) · boom (hook, title, CTA: 1–3 per video) · thud (text slams, keyword pops) · pop (icons, cards) · click (buttons, score reveal) · tick (counters) · ding (checklist items) · chime (success, improvement) · sparkle (logo/AI shine) · error (weak point, wrong) · glitch (tech transitions) · bloop (chart bars).

**SFX density rules:**
- Every graphic that enters gets a sound. Every list item gets one too (dings or pops, one per item).
- Every jump cut with nothing else within 0.4 s gets a soft swish (gain about 0.35).
- Big moments stack sounds: riser → boom → sparkle on the title and the CTA.
- Gains: boom 0.8–1.0, whoosh, pop and thud 0.6–0.85, ding and chime 0.55–0.7, swish and bloop 0.35–0.5.
- Never put SFX on caption words themselves (too busy). Never let two booms land within 3 s.
- Write the cues as `cues.json` (`[{"t": 1.25, "sfx": "whoosh", "gain": 0.7}]`), timed from word timestamps, so they land on the same anchors as the animations.

**Music:**
1. If the user put a track in `raw/` (royalty-free only: YouTube Audio Library, Pixabay Music, or their own), use it. Never download or use copyrighted songs.
2. Otherwise generate an original bed: `python scripts/music.py .work/<name>/music.wav --duration <video length> --mood <mood>`. Moods:
   - upbeat: promo, tech, education
   - corporate: business, explainer
   - chill: vlog, lifestyle
   - cinematic: story, travel, emotional
   - energetic: sports, gaming, hype

   Use `--seed N` for a different variation. Instrumental only: soft pads, bass, light plucks and drums, no lead melody fighting the voice.
3. Mix it under the voice; mix.py does all the voice-friendly processing:
```bash
python scripts/mix.py --voice .work/<name>/cut.mp4 --cues .work/<name>/cues.json --music .work/<name>/music.wav --video <rendered video> --out output/<name>.mp4
```
   mix.py cuts the music under 40 Hz and dips it -6 dB at 2.5 kHz, where the voice lives. It also ducks the music gently under the voice, fades it in and out, and normalizes the whole mix to -14 LUFS. At the end it prints the **ducked music level**: aim for -27 to -24 LUFS (the voice is -14). Adjust `--music-lufs` if it says too quiet or too loud.
   Note: hard ducking buries music under near-continuous talking-head speech. The gentle 2:1 default is deliberate.
- With animated (Remotion/HyperFrames) renders, keep the render's own audio silent or voice-only, and do all music and SFX in mix.py. Then re-mixing never needs a re-render.

## Thumbnail (no API key needed)

**Every finished video gets a cover/featured image, unasked** (user rule, 2026-12-21): catchy, and a viewer must get
what the video is about WITHOUT opening it. Default tool = `scripts/featured.py` (headless Chrome, free, local).
Default = the 9:16 cover (drop `--portrait` and use `_thumb.jpg` only for a 16:9 video):
```bash
python scripts/featured.py --portrait --out "thumbnail/<Video Title>/<name>_thumb_9x16.jpg" --hero <mascot pose PNG | video frame JPG> [--frame] \
    --logo <brand logo> --hook "Developer ka pa ba<br>sa <b>AI era?</b>" --top DEV --bottom EVOLUTIONIST \
    --from "Manual coder" --to "AI-powered dev"
```
- 9:16 layout: logo top centre, hook + 2-line keyword + strip in y 270-800, hero big below (inside TikTok's 3:4 grid crop).
- 16:9 layout: hero big on the left (happy face, thumbs-up/celebrate pose; `--frame` for a real video frame), right:
  a Taglish **hook question** (46px, `<b>` part cyan) -> the **2-line keyword** (huge, line 2 in the accent) ->
  a **"before -> after" strip** (orange old way -> green new way) that IS the video's message. Logo top-right.
- Text = the video's ONE idea in <= ~12 words. Never repeat the title word-for-word; never promise what the video
  doesn't deliver. Long keyword (> 12 letters on a line) -> lower `--word-px`.
- Writes `<name>_thumb.jpg` (1280x720) + `_2560.jpg` + the filled `.html` (tweak it and re-shoot for a variant).
- Portrait: use `<br>` in `--hook` to break it into 2 lines; `--word-px` defaults to 132 (fits a 12-letter line).
- **Check before showing:** read the JPG back, AND a small copy (180x320 for 9:16, 320x180 for 16:9): keyword +
  face must still read; spelling exact; nothing cut off at an edge.
- Talking explainers: hero = `assets/mascot/poses/thumbs-up.png` (or `celebrate.png`), logo = `assets/brand/logo.png`
  from the film folder; keyword = the film's hero word; strip = the film's colour story.

## Social caption + 7 tags (always, after video + thumbnail)

Write it yourself (no tool, no API) - short, Taglish, in the user's voice (`~/.talking-explainer/profile/voice.md`):
- **3 lines max:** (1) the hook question, (2) the one insight, (3) the payoff / call to action. 1-2 emoji total.
- **Exactly 7 hashtags** on their own line: 1 = the video's keyword, 2-3 topic, 1-2 niche/audience (e.g.
  #FilipinoDeveloper), last = the brand (#HeartcodedTutorial). CamelCase, no spaces, no made-up claims.
- Save to `<film or output folder>/renders/social-caption.txt` AND `thumbnail/<Video Title>/<name>_caption.txt`, and paste it in
  the reply so the user can copy it.

## 9:16 vertical (TikTok / Reels / Shorts)

**9:16 is the default (see the contract at the top).** Never build both orientations.
- New talking explainer -> portrait from the start, 60-90s: scaffold as usual, then BEFORE the storyboard run
  `python explainer/talking-explainer/scripts/port-portrait.py <film> <film>-9x16` on the fresh scaffold and work
  only in the `-9x16` folder (portrait zones, 1080x1920 starter, presenter bottom-left). Storyboard in the portrait
  zone law (talking-explainer SKILL.md §Portrait) and give workers a normal BUILD prompt (not PORT - there is no
  16:9 source). Ship with `render-final.mjs <slug>-1080x1920p60`. (First native-portrait film: verify the scaffold
  port works on an empty film before briefing workers.)
- Footage edits -> reframe to 1080x1920 at step 3 (`references/recipes.md` §Reframe).
- An existing 16:9 talking explainer -> reframe with FFmpeg, ~0 tokens, no rebuild (sync and lip sync stay exact):
```bash
ffmpeg -i in-16x9.mp4 -filter_complex "[0:v]split=2[a][c];[a]crop=1240:1020:640:30,scale=1080:888:flags=lanczos,pad=1080:998:0:110:color=0xF5F4F7[top];[c]crop=640:546:0:362,scale=1080:922:flags=lanczos[bot];[top][bot]vstack,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -preset slow -crf 18 -r 60 -c:a copy -movflags +faststart out-9x16.mp4
```
  Top = 110px clear for the app's tabs, then the stage (x 640-1880 of the landscape frame); bottom = the presenter
  as a full-width medium shot (head to knee). Don't blur-fill or mask-merge the presenter strip - both left a
  visible box/seam; the full-width medium shot is clean. Check 3-6 frames with `frames.py ... --at` (no `--zone`).

Quick frame-grab alternative: pick 3 to 5 candidate frames with a clear face or action, look at them, and keep the best one. Then add 2 to 4 words of bold text:
```bash
ffmpeg -ss 4.2 -i output/x.mp4 -frames:v 1 -vf "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=contrast=1.15:saturation=1.35,unsharp=5:5:0.8,drawtext=fontfile='C\:/Windows/Fonts/ariblk.ttf':text='GRABE TO':fontsize=150:fontcolor=yellow:borderw=12:bordercolor=black:x=60:y=h-th-60" -q:v 2 thumbnail/x_thumb.jpg
```
Make it 1280x720 for YouTube or 1080x1920 for Shorts/Reels covers. For AI-generated, face-consistent thumbnails, use the `youtube-thumbnail` / `youtube-packaging` skills (they need a GEMINI_API_KEY in `kits/claude-youtube-editor/.env`) and copy the results into `thumbnail/`.

## Talking explainer (animated presenter, no footage)

Bundled at `explainer/` (from brewed-ops/talking-explainer by Kenneth Villar, MIT - keep `explainer/LICENSE`).
When the user asks for a talking explainer / talking mascot / their own talking character, read and follow
`explainer/talking-explainer/SKILL.md` exactly - `<skill>` there = `explainer/talking-explainer`, `<kit>` =
`explainer/explainer-kit`, `<engine>` = `explainer/spatial-film` (all relative to this skill folder).
- **WHICH VOICE, first of all:** §Voice Switch. ElevenLabs ON = skip STEP 0; transcribe only for `--sync`.
- **STEP 0, always, before transcribing the user's recording:** studio voice (§Studio voice), then on that `_studio` file clean stutters + repeats (§Clean up stutters; its `--max-pause` covers the
  pauses too). Only when `scan` finds nothing to drop: strip dead air from the user's take with `scripts/deadair.py <take.mp3>
  raw/<name>_clean.mp3 --noise -42 --min-silence 0.25 --keep 0.12 --from <first word s>` (TIGHT: every pause > 0.25s
  -> 0.12s - the user watched a 0.35s-pause film and asked for the pauses gone; head/tail trimmed, crossfaded;
  the original is never touched; `--dry-run` first). Tell the user how many seconds were removed. The clean take
  is the film's clock (`--mp3` to the scaffold). Never tell the user the recording is left uncut.
- **AUTOMATIC STEPS: run all of these unasked - the user only hands over a recording.** From the film
  root, `<te>` = `explainer/talking-explainer/scripts` in this skill:
  1. After `transcribe.py`: `python <te>/wordcheck.py` (misheard names -> fixed on screen through `src/timing/fixes.json`; unclear
     words listed), then read the transcript for wrong MEANING. Tell the user time + both words with the storyboard. A name
     whisper keeps mishearing goes into `~/.talking-explainer/profile/glossary.json`.
  2. Scenes: write `src/scenes.json` from the approved storyboard and run `python <te>/scene.py` (9 templates: hero, versus, chat,
     tiles, checklist, steps, result, strike, endcard; the format is in its docstring). A worker agent builds ONLY a scene no
     template can tell. Vary the templates; never the same one twice in a row.
  3. **HYPE MODE - APPROVED DEFAULT for every talking explainer**:
     the mascot's acting + cartoon sounds. Match the intensity of `templates/hype-mode/` (hype.json + scenes.json of the approved
     27s sample: 18 beats, longest gap 2.8s; look.png = the look). Turn it down only when the user asks; "PRO MODE" = §PRO MODE instead. Write `src/hype.json`, run `python explainer/spatial-film/scripts/hype.py`,
     then build-presenter.py and scene.py. One mood per beat (`hype.py --list`: enter, closeup, shock, no, angry, tired, think, idea,
     flex, win, wink, money, scared, point) sets expression, body move, comic effect and sound together. Put it on the word that MEANS
     it, a beat every ~1.5-3 s, `enter` + `closeup` in the hook (stage empty; a `hero` scene without items = headline only, for a later close-up), one `win` per ~30-40 s and at most 5 scene shakes per film; no hop or jump under a card his head would cover. A new character
     needs `expressions.py <mascot_dir>` once. The voice always stays clearly louder than the sounds.
  4. Captions: `python <te>/build-captions.py` - the APPROVED look (red box on the spoken word, beside the presenter, 2026-12-22).
     On every talking explainer. Do not change its colour, size or place unless the user asks. Keep x 420-920, y 1330-1540 empty.
  5. `assemble.py`, then `python <te>/precheck.py --at <fast moments>` BEFORE `render-final.mjs`: exit 1 = fix first, never render.
     Look at its `precheck.jpg` once.
  6. Cover: `scripts/featured.py --portrait --variants covers.json` - 3 covers (different hook, keyword, pose, colour); show
     `_options.jpg`, recommend one, and deliver that one, also inside `renders/` (contract 2b).
- CiriaQ edition: icons are **Lucide** (ISC) - **no credit line** in the video description. Never reintroduce Solar.
- Setup check: `node explainer/explainer-kit/scripts/setup-check.mjs`. Profile lives in `~/.talking-explainer/profile/`.
- Films go to `<WORKSPACE>\output\explainers\<Episode Name>\` unless the profile says otherwise; the cover sits beside the video in `renders/` (contract 2b).
- **Portrait by default** (§9:16 vertical). **After the render (last steps, unasked):** the 9:16 cover with
  `scripts/featured.py --portrait` (§Thumbnail), then the short caption + 7 tags (§Social caption); hand all three
  over together. Token budget: 60-90s scripts, 8-10 scenes from templates (no workers), review contact sheets sparingly.
- No demo presenter is bundled: the user makes their own with `CiriaQ-mascot-prompts.md` (repo root; ChatGPT,
  3 sheets, every head front-facing) - full reference:
  The user's own character: `explainer/explainer-kit/references/mascot-sheet-prompt.md` (blink-fit needs `torch`).
- **Your own mascot** lives in `~/.talking-explainer/profile/mascot-talking/`. Fit that worked for a front-facing sheet:
  `blink-fit.py <dir> --band 0.36,0.57 --scales 0.22,0.95 --min-score 0.6` then `mouth-fit.py <dir> --band 0.36,0.57 --min-score 0.6`.
  Make every head front-facing in the pose sheet; turned heads fail the fit.

## PHOTO STORY (a script + the user's pictures)

When the user gives a script AND pictures for its parts ("photo story", "script plus picture", "gamitin mo itong mga larawan"). Each
picture shows while its paragraph is spoken. **With the mascot by default** (picture above, HYPE MODE presenter + captions below);
"walang mascot" / "larawan lang" = pictures fill the screen, captions centred. The user's prompt form: `PHOTO-STORY-PROMPT.md`.

1. **Match:** pictures sit in `raw/<Video Title>/`, `1.jpg` = paragraph 1 (`2a`, `2b` = two in paragraph 2); the last paragraph (follow)
   needs none. **Look at every picture** (Read). Say so when one does not fit its line, is too small or blurry, or shows private data
   (passwords, IDs, addresses, other people's names). A missing one = §SCENE ART or a normal scene; never take pictures from the web unasked.
2. **Plan + OK:** §Voice Switch picks the voice. Show a table (line, picture, headline, mascot mood) + the credits, WAIT for the OK.
3. **Voice** as in §Voice Switch (`--sync` included), into `.work/<slug>/voice/` (`vo.mp3` + `vo-words.json`). A recording: §Studio voice,
   stutters, dead air, transcribe, then put it there under the same two names and write `script.txt` from its transcript.
4. **Film:** `node explainer/talking-explainer/scripts/new-talking-explainer.mjs "<films>/<Episode Name>" --name <slug> --mp3 <vo.mp3>`, write
   `src/story.json` (format: docstring of `<te>/photo-story.py`), then from the film root
   `python <te>/photo-story.py --voice <folder> --plan` (checks the pictures) and the same without `--plan` (builds everything).
   - `focus` = the face or object that must stay in view. A screenshot or a picture with text: `"fit": "whole"`, and no headline over it.
   - Tall picture + mascot: leave out its headline, the picture gets bigger. Headlines are short; the captions already show the words.
   - A part without a fitting picture = `"scene"`: any template of `scene.py`, timed by words. More scenes than paragraphs: split the
     paragraphs in a second script file for the film (the words must stay the same). A busy diagram: show it whole, then a crop of the part being said.
   - Beats as in HYPE MODE, one every ~1.5-3 s, but no `closeup` over a picture, and no `tired` under a full checklist (its Zzz covers the last row).
5. `precheck.py`, look at `precheck.jpg` once, `render-final.mjs`, loudness, cover + caption + 7 tags, as for every talking explainer.
Pictures only zoom, pan and cut: never promise that a person in a photo will move or talk, and never change what a real person does or looks like.

## PRO MODE (the business look of a talking explainer)

When the user says "PRO MODE" (or asks for a professional / business / client explainer). HYPE MODE stays the default for everything else.
The mascot is waist-up and only talks, blinks, points and nods; no comic effects, no cartoon sounds. White background, navy + red, a header
with a progress line, charts that draw themselves, sentence captions beside his head, quiet clicks, corporate music. Look: `templates/pro-mode/look.png`.
- Build it as a PHOTO STORY (same steps, voice, plan + OK): `src/story.json` with `"look": "pro"` and `"topic": "<short topic>"`; example parts in
  `templates/pro-mode/story.json`. `photo-story.py` then runs `<te>/pro.py` instead of hype.py, scene.py, build-brand.py and build-captions.py.
- `beats` are poses, one every ~3-5 s: `["present", "word"]`, `point`, `think`, `thumbs-up`, `idle`. The wave on the end card comes by itself.
- Extra scene templates: `quote`, `trend`, `kpi`, `bars`, `flow` (format: docstring of `pro.py`). Every template of `scene.py` works too.
- Headlines state the point, two lines at most, one word in red. A chart keeps its "Sample data" tag unless the script gives real numbers and a source.
- precheck, render, loudness, cover, caption: as always.

## AFFILIATE PRO (product videos with the user's affiliate link)

When the user says "Affiliate Pro" or sends a product photo + description (+ shop link). IT, gadgets, computer parts. 9:16, 35-55 s, dark "tech lab" look,
PRO MODE's presenter, red active-word captions. Look: `templates/affiliate-pro/look.png`; a full `story.json` beside it.
- **Script, 6 paragraphs:** problem hook -> "ito ang gamit ko" (X-Ray) -> 3 benefits -> specs in plain words -> honest verdict (for whom, for whom NOT, one buying tip) -> question + "Nasa caption ang link."
- **Honest:** check the specs on the maker's site or 2-3 sources; what does not agree stays out or is "ayon sa seller". Only what the user told you about their own use:
  a line you wrote for them needs their yes. No price, no fake review, never change the product's shape or colour (crop and remove listing text only).
- **Link:** never in the video, only in the caption. No commission wording anywhere, in the video or the caption. Never open the link. The header says "Affiliate video": keep it, it is the disclosure.
- Folders: photos in `raw/Affiliate Pro/Affiliate NNN - <Product>/`, film in `output/explainers/Affiliate Pro/...`. Video + 3 covers + 3-line caption + 7 tags as always.
- Build as a PHOTO STORY with `"look": "affiliate"`, `"topic": "Affiliate video"`; scenes `swap`, `xray`, `specs`, `verdict`, `cta` (docstring of `<te>/affiliate.py`), beats = PRO MODE poses.
- **Plan + OK** as in PHOTO STORY: show the script and the voice credits, WAIT for the OK. Skip it only for a user who said so themself.
- TikTok Shop treats still-only videos as low quality: ask once for a 5-10 s phone clip of the real product.

## SCENE ART (no pictures? draw them from the script)

When a script comes without pictures, or the user says "gawan mo ng larawan / generate images", draw 3-4 pictures yourself: free, no AI
image service, no copyright problem. They are clean drawn screens and diagrams, never photos: say so, and never call them real recordings.

1. **Pick** the 3-4 parts a viewer must SEE: the demo input, the analysis, the result, the pipeline. The other parts stay `"scene"` templates.
2. **Draw** `.work/<slug>/art/1.html`, `2.html`...: only what goes inside `<body>`, 1880x1496. Start from the closest one in
   `templates/scene-art/` (`1-upload-demo`, `2-pipeline`, `3-detection`, `4-report`) and redraw it for THIS script: another object, layout
   and colours, not only other words. Classes and the `{{icon size colour}}` form: docstring of `scripts/scene_art.py`.
   Text 46 px or bigger, few words, Taglish as in the script. Only facts the script says; a sample result is labelled as possible or sample. No real logos, names or faces.
3. **Shoot:** `python scripts/scene_art.py .work/<slug>/art "raw/<Episode Name>"`, then look at `sheet.jpg` once: spelling, boxes on the
   right thing, nothing cut off. It needs a minute or two; run it beside the voice step.
4. Use them as a PHOTO STORY with `"fit": "whole"` and no headline.

## Other installed skills — when to hand off

CiriaQ (FFmpeg) is the default: fast, local, no API keys. Hand off when the user wants:
- **Animated motion graphics, explainer beats, kinetic titles** → `hyperframes`, `video-storytelling`, `hyperframes-video-beats`, `style-library`, `gsap` (Herk Edit Kit, HTML/GSAP) or `remotion-best-practices` / `remotion-create` (React/Remotion).
- **Full Herk-style long-form edit** → `edit-video` (`cut-silences` → `cut-mistakes` → visuals → render). **Reels with story-driven cuts** → `short-form-edit`. **Brand reel** → `motion-showreel`. **Video from a website** → `website-to-hyperframes`. **Video from scratch / no footage** → `make-a-video`.
- **Claude YouTube Editor pipeline** (`clean-cut` → `clean-audio` → `make-tsx` → `suggest-sfx` → `packaging`/`thumbnail`). Set your look once with `brand-setup`. `fake-screencast` turns screenshots into a fake screen recording.
- Many kit steps need API keys (ElevenLabs/AssemblyAI transcription, Gemini thumbnails) and one-time setup (`npm install` in the Herk kit, a Python venv in the YouTube kit). If those are missing, do the job with CiriaQ's local tools (faster-whisper + FFmpeg) and tell the user what the kit version would add.

## References

- `references/recipes.md` — copy-paste FFmpeg recipes for every effect above.
- `scripts/jumpcut.py` — silence removal / jump cuts (`--selftest` to verify).
- `scripts/captions.py` — whisper transcription → animated ASS captions (`--selftest` to verify).
- `scripts/sfx.py` — builds the royalty-free SFX library in `assets/sfx/` (`--list`, `--selftest`).
- `scripts/music.py` — generates an original, voice-friendly music bed by mood (`--selftest`).
- `scripts/voice.py` — studio voice: noise cancellation, EQ, de-ess, even loudness; runs first on every take (`--selftest`).
- `scripts/elevenlabs.py` — Voice Switch: script -> voice + word times through ElevenLabs (paid, needs the user's key; `--selftest` is free).
- `scripts/destutter.py` — stutters, false starts, repeated lines and breaths out of a voice recording (`--selftest`).
- `scripts/deadair.py` — dead air out of a voice recording (audio only) (`--selftest`).
- `scripts/scene_art.py` — SCENE ART: draws the pictures of a script without pictures (`--selftest`); examples in `templates/scene-art/`.
- `scripts/featured.py` — cover / thumbnail for every finished video, `--portrait` = 9:16 default (`--selftest`); templates in `templates/featured-image/`.
- `explainer/talking-explainer/scripts/` — `scene.py` (scene templates), `build-captions.py` (red active-word captions),
  `photo-story.py` (script + pictures -> whole film), `pro.py` (PRO MODE look), `affiliate.py` (AFFILIATE PRO look), `expressions.py` (emotion faces -> eye patches), `wordcheck.py` (wrong words), `precheck.py` (check before the render); all but expressions.py have `--selftest`.
- `scripts/mix.py` — voice + timed SFX cues + ducked music → -14 LUFS, optionally muxed onto a video (`--selftest`).
