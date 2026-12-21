# promo-v2: the approved house style

This is the reference edit the user approved: `output/1_promo_youtube_v2.mp4` (not included), a 54s promo for YouTube 16:9. Every new edit should match this look and sound unless the user asks otherwise.

## Files (copy to `.work/<name>/` and adapt; never edit them in place)

| File | What it does | What to change per video |
|---|---|---|
| `prep.py` | Builds the cut list (REMOVE ranges), crop, fps=30, voice cleanup and -14 LUFS → `motion/public/cut.mp4`. It remaps word timestamps and caption FIX words → `motion/src/data.json` (captions break at 3 words or punctuation). Run `--data-only` to rebuild the JSON without re-cutting. | `SRC`, `DUR`, `REMOVE`, `FIX`, and the crop (screen recordings only) |
| `motion/src/Main.tsx` | Remotion composition. Components: Background (punch-ins, emotional push-in, grade), Flash, Big (slam or shake text), TitleReveal, TopTag, Panel + CheckItem / Card / Chart, Journey, CTA, SeeYa, Captions. | The beat list in `Main` (word indexes → which component), plus texts and HIDE ranges for captions |
| `motion/src/Root.tsx`, `index.ts`, `package.json`, `tsconfig.json` | Remotion boilerplate | nothing |
| `cues.py` | SFX cue sheet timed to the same word anchors → `cues.json` for `scripts/mix.py` | Mirror the beats you put in Main.tsx |

Setup for `motion/`: create a junction to installed modules instead of reinstalling:
`cmd /c mklink /J node_modules "<WORKSPACE>\kits\claude-youtube-editor\remotion\node_modules"`.
Remove the `<Sfx>` elements from Main.tsx, or keep the render silent apart from the voice. All SFX and music go through `scripts/mix.py`, so re-mixing never needs a re-render.

Render: `npx remotion render src/index.ts Main ../02_motion.mp4 --codec=h264 --crf=16`. After that:
1. Convert to tv-range yuv420p (Remotion outputs full-range yuvj420p).
2. Run `scripts/mix.py` with the cues and the music.

Before rendering the whole video, render about 12 test stills (`npx remotion still ... --frame=N --scale=0.5`), tile them into one sheet and check them.

## Design tokens

- Font: Montserrat 900/800/700 (`@remotion/google-fonts/Montserrat`)
- Yellow `#FFD60A` (hook text, active caption word, keywords, CTA pill)
- Blue `#3B82FF` → purple `#7C3AED` gradient (the "AI" pill, chart bars)
- Green `#2EE59D` (checks, improvement); red `#FF4D5E` (weak area)
- Panels: `rgba(9,17,38,0.80)`, 30px radius, 2px white/12% border, blur 12px, on the right side (right 60, top 150, width 560–600)
- Text outline: 16-direction text-shadow 8–9px black plus a drop shadow
- Grade: `contrast(1.08) saturate(1.18) brightness(1.03)` plus a soft radial vignette
- Motion: spring pops (damping 9–15), slam from 2.4× scale, shake that decays over 18 frames, white flash on the hook, title and CTA

## Pacing (54s reference)

- About 11 animated beats.
- About 43 SFX cues (roughly 0.8 per second).
- Music bed at -25 LUFS after ducking.
- Final export at -14 LUFS.
