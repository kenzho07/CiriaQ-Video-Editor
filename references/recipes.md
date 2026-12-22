# FFmpeg recipes

Conventions: `in.mp4` input, `out.mp4` output, 30 fps, vertical 1080x1920 unless noted.
Add `-c:a copy` when the audio is untouched, otherwise `-c:a aac -b:a 192k`.
Time windows use `enable='between(t,START,END)'` (works on most filters) or expressions on `t`.

## Contents
Reframe · Cutting · Motion (zoom/shake) · Speed · Transitions · Glitch & stylize · Color · Text & overlays · Captions · Audio · Export

---

## Reframe

**16:9 → 9:16 with blurred background (most common)**
```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.08[bg];[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1" -c:a copy out.mp4
```

**Center crop to 9:16 (subject centered)** — shift `x` to follow the subject (e.g. `x=iw*0.3`).
```bash
ffmpeg -i in.mp4 -vf "crop=ih*9/16:ih,scale=1080:1920,setsar=1" -c:a copy out.mp4
```

**Square 1:1:** `-vf "crop='min(iw,ih)':'min(iw,ih)',scale=1080:1080"`

## Cutting

**Trim (frame-accurate):** `ffmpeg -ss 12.5 -to 20 -i in.mp4 -c:v libx264 -crf 16 -c:a aac out.mp4`

**Join clips of the same format:**
```bash
# list.txt lines:  file 'clip1.mp4'
ffmpeg -f concat -safe 0 -i list.txt -c copy out.mp4
```
Different resolutions/fps → normalize each first: `-vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1" -ar 48000`.

**Jump cuts / remove silence:** `python scripts/jumpcut.py in.mp4 out.mp4 --noise -35 --min-silence 0.35 --pad 0.08`
(raise `--noise` toward -30 for noisy rooms; `--dry-run` prints the segments.)

**Keep several ranges in one pass:**
```bash
ffmpeg -i in.mp4 -vf "select='between(t,0,4.2)+between(t,6,11.5)',setpts=N/FRAME_RATE/TB" -af "asetnsamples=48,aselect='between(t,0,4.2)+between(t,6,11.5)',asetpts=N/SR/TB" out.mp4
```

## Motion

**Static punch-in 115% (alternate on every other jump cut):**
`-vf "crop=iw/1.15:ih/1.15,scale=1080:1920,setsar=1"`

**Slow push-in (Ken Burns), 1.0 → 1.2 over the clip** — upscale first to avoid jitter:
```bash
ffmpeg -i in.mp4 -vf "scale=2160:3840,zoompan=z='min(1+0.0015*on,1.2)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30" -c:a copy out.mp4
```

**Zoom bounce on beats** (times in seconds; `on/30` = time at 30 fps):
```bash
-vf "scale=2160:3840,zoompan=z='if(between(on/30,2.0,2.15)+between(on/30,4.0,4.15),1.15,1)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30"
```
For a beat grid at BPM `B`: beats are at `k*60/B`. Use `lt(mod(on/30,60/B),0.12)` as the condition to bounce on every beat.

**Camera shake (window 3.0–3.5 s):**
```bash
-vf "crop=iw-60:ih-60:x='30+if(between(t,3,3.5),25*sin(t*70),0)':y='30+if(between(t,3,3.5),25*cos(t*53),0)',scale=1080:1920"
```
Constant handheld feel: amplitude 4–6, frequency `t*7`.

## Speed

**Whole clip 2× / 0.5×:**
- fast: `-vf "setpts=PTS/2" -af "atempo=2.0"`
- slow: `-vf "setpts=PTS*2" -af "atempo=0.5"` (atempo range 0.5–100; chain for more)
- smooth slow-mo: `-vf "setpts=PTS*2,minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc"` (slow to render)

**Speed ramp (normal → 3× → slow-mo hit → normal):** trim pieces, change speed, concat.
```bash
ffmpeg -i in.mp4 -filter_complex "\
[0:v]trim=0:2,setpts=PTS-STARTPTS[v1];\
[0:v]trim=2:5,setpts=(PTS-STARTPTS)/3[v2];\
[0:v]trim=5:6,setpts=(PTS-STARTPTS)*2.5,fps=30[v3];\
[0:v]trim=6,setpts=PTS-STARTPTS[v4];\
[v1][v2][v3][v4]concat=n=4:v=1:a=0[v]" -map "[v]" -an ramp.mp4
```
Ramps usually go under music, so drop the original audio (`-an`) and add music after.

**Freeze frame for 1 s at frame 90:** `-vf "loop=loop=30:size=1:start=90,setpts=N/FRAME_RATE/TB"` (audio: insert 1 s silence or let music carry).

**Reverse (short clips only, loads into RAM):** `-vf reverse -af areverse`

## Transitions

**Crossfade-family between two clips** (`offset` = clip1 duration − transition duration; both clips same size/fps):
```bash
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.3:offset=4.7[v];[0:a][1:a]acrossfade=d=0.3[a]" -map "[v]" -map "[a]" out.mp4
```
Good `transition=` values: `fade`, `fadewhite` (flash), `fadeblack`, `zoomin`, `slideleft`, `smoothleft` (whip-like), `wipeleft`, `circleopen`, `radial`, `hblur`, `pixelize`, `dissolve`.

**Flash white into a clip:** `-vf "fade=t=in:st=0:d=0.15:color=white"`
**Flash at time T mid-clip:** `-vf "eq=brightness=1:enable='between(t,T,T+0.06)'"`
**Whip pan feel:** `xfade=transition=smoothleft:duration=0.2` + add `gblur=sigma=20:enable='between(t,OFFSET,OFFSET+0.2)'` + whoosh SFX.

## Glitch & stylize

- RGB split: `rgbashift=rh=-10:bh=10:enable='between(t,2,2.25)'`
- Chroma glitch + noise: `rgbashift=rh=-12:gv=6:bh=12,noise=alls=50:allf=t:enable='between(t,2,2.2)'`
- Pixelate hit: `pixelize=w=24:h=24:enable='between(t,2,2.1)'` (ffmpeg 6+)
- Film grain: `noise=alls=8:allf=t+u`
- Vignette: `vignette=PI/5`
- Cinematic letterbox 2.39:1 on 16:9: `drawbox=x=0:y=0:w=iw:h=ih*0.12:color=black:t=fill,drawbox=x=0:y=ih*0.88:w=iw:h=ih*0.12:color=black:t=fill`
- Blur-in intro: `gblur=sigma=40:enable='lt(t,0.4)'` then hard reveal (pair with whoosh)
- Sharpen soft phone footage: `unsharp=5:5:0.6`

## Color

Fix first: `eq=brightness=0.03:contrast=1.08:saturation=1.1:gamma=1.0`

Looks (append after the fix):
| Look | Filter |
|---|---|
| Teal & orange | `colorbalance=rs=-0.06:bs=0.10:rh=0.10:bh=-0.08,eq=contrast=1.1:saturation=1.15` |
| Warm vlog | `colortemperature=temperature=5200,eq=saturation=1.12` |
| Moody / dark | `eq=contrast=1.15:brightness=-0.04:saturation=0.8,curves=preset=darker,vignette=PI/5` |
| Vintage / film | `curves=preset=vintage,noise=alls=10:allf=t+u,vignette=PI/4` |
| Clean bright (product) | `eq=brightness=0.04:contrast=1.05:saturation=1.08,unsharp=5:5:0.5` |
| B&W high contrast | `hue=s=0,eq=contrast=1.3` |
| Velocity punchy | `eq=contrast=1.25:saturation=1.3,curves=preset=strong_contrast` |

LUT (`.cube` from the user): `lut3d=mylook.cube` (run from the LUT's folder).
Exposure check: `-vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG" -f null -` (YAVG ~90–130 is healthy for 8-bit).

## Text & overlays

**Hook text, first 2.5 s** (escape `:` and `'` in text; `\:` inside the filter):
```bash
-vf "drawtext=fontfile='C\:/Windows/Fonts/ariblk.ttf':text='WAIT FOR IT':fontsize=96:fontcolor=white:borderw=8:bordercolor=black:x=(w-tw)/2:y=h*0.18:enable='lt(t,2.5)'"
```
**Text pop-in (alpha fade 0.15 s):** add `:alpha='if(lt(t,0.15),t/0.15,1)'`.

**Progress bar** (DUR = video length in s):
```bash
ffmpeg -i in.mp4 -f lavfi -i "color=c=yellow:s=1080x14" -filter_complex "[0:v][1:v]overlay=x='-W+W*t/DUR':y=H-14:shortest=1" -c:a copy out.mp4
```
**Logo/watermark top-right:** `-i logo.png -filter_complex "[1]scale=180:-1,format=rgba,colorchannelmixer=aa=0.8[l];[0][l]overlay=W-w-40:60"`
**B-roll picture-in-picture or cutaway:** `[0][1]overlay=enable='between(t,5,8)'` (scale b-roll to 1080x1920 first for a full cutaway).
**Green-screen overlay (memes/emoji):** `[1]colorkey=0x00FF00:0.3:0.1[k];[0][k]overlay`

## Captions

1. Generate: `python scripts/captions.py in.mp4 captions.ass --style pop --words 3 --model small --lang tl`
   Styles: `pop` (big center, yellow active word, scale pop), `clean` (bottom, white, 5 words), `karaoke` (words fill as spoken).
2. Review/fix the text in `captions.ass` (spelling of names, Taglish words) — it's plain text.
3. Burn in (run in the folder containing the .ass):
```bash
ffmpeg -i in.mp4 -vf "ass=captions.ass" -c:a copy out.mp4
```
SRT instead (for upload as separate subtitles): `--format srt`.

## Audio

**Voice cleanup chain:**
```bash
-af "highpass=f=80,lowpass=f=13000,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=60,loudnorm=I=-14:TP=-1.5:LRA=9"
```
**Music bed ducked under voice + final loudness:**
```bash
ffmpeg -i video.mp4 -stream_loop -1 -i music.mp3 -filter_complex "\
[0:a]asplit[v][sc];\
[1:a]volume=0.35[m];\
[m][sc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=350[duck];\
[v][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k out.mp4
```
**Music fade out last 2 s:** `afade=t=out:st=DUR-2:d=2`
**SFX at times (whoosh at 3.2 s, pop at 7.0 s):**
```bash
ffmpeg -i video.mp4 -i whoosh.wav -i pop.wav -filter_complex "[1]adelay=3200|3200[s1];[2]adelay=7000|7000[s2];[0:a][s1][s2]amix=inputs=3:duration=first:normalize=0[a]" -map 0:v -map "[a]" -c:v copy out.mp4
```
**Check loudness:** `ffmpeg -i out.mp4 -af ebur128=peak=true -f null - 2>&1 | tail -12`

## Export

| Target | Command flags |
|---|---|
| TikTok / Reels / Shorts | `-vf "scale=1080:1920,fps=30" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart` |
| YouTube 1080p | `-vf scale=1920:1080 -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart` |
| YouTube 4K | `-c:v libx265 -crf 20 -tag:v hvc1 -pix_fmt yuv420p10le -c:a aac -b:a 320k` |
| Fast (NVIDIA) | `-c:v h264_nvenc -preset p7 -rc vbr -cq 19 -b:v 0 -pix_fmt yuv420p` |
| GIF preview | `-vf "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif` |
| Thumbnail | `-ss 3 -i in.mp4 -frames:v 1 -q:v 2 thumb.jpg` |

Keep 60 fps (`fps=60`) only when the source is 60 fps (gaming, sports).
