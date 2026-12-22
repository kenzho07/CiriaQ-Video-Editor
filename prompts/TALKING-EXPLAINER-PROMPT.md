# Talking Explainer — prompt template (Heartcoded Tutorial)

Copy this, fill in the [ ], and send it to Claude.

```
Gamit ang CiriaQ Video Editor, gawan mo ako ng talking explainer (Heartcoded Tutorial profile).

Topic: [hal. Paano gumawa ng Gmail account]
Audience: [hal. mga nagsisimula pa lang sa computer, senior citizens, students]
Main message (isang pangungusap): [hal. Kaya mong gumawa ng sariling Gmail sa loob ng 5 minuto]
Uri: [concept na may analogy / step-by-step tutorial ng totoong app o website]
Haba: [hal. 60-90 seconds]
Format: 9:16 TikTok/Reels/Shorts (default) [o 16:9 YouTube kung kailangan]
(Kasama na palagi: 9:16 cover + maikling caption + 7 tags)
Voiceover: automatic (may recording sa raw/ = boses ko; script ang nasa prompt = ElevenLabs)
Dapat kasama: [mga punto, numero o facts na gusto mong mabanggit]
Iwasan: [hal. walang personal info sa screen, huwag banggitin ang X]

Ipakita muna ang script, tapos ang storyboard bago mag-build.
```

## Quick version

```
Gawan mo ako ng talking explainer about [topic] para sa [audience]. Taglish, 60-90 seconds.
```

## May script ka na? (ElevenLabs ang magbabasa)

```
Gawan mo ako ng talking explainer gamit ang script na ito:

[i-paste ang buong script, may blankong linya sa pagitan ng bawat talata]
```

Claude shows the final script and the credits it needs first. Nothing is paid until you say ok.

## What happens next

1. Claude writes the script and gives it to you as plain text.
2. **You record ONE MP3** (skip this with ElevenLabs) reading the whole script: quiet room, natural pace, no editing.
   Save it, e.g. `raw/[topic]-vo.mp3`, then say "nandito na yung recording: raw/[topic]-vo.mp3".
3. Claude shows the storyboard (one scene per paragraph). Reply "ok" or ask for changes.
4. If your own app or screen will appear, Claude first lists what will be shown so you can check it for privacy.
5. Wait for the render (1-3 hours). The MP4 goes to `output/explainers/[topic]/`.

## Tips for a good result

- **One clear message.** One video = one idea. Split a big topic into a series.
- **Tutorial of a real app/website:** name the exact app and the steps. Claude builds a real walkthrough,
  not an analogy.
- **Give your own facts** (prices, dates, steps) when you have them, so nothing is guessed.
- **Recording:** if you slip, repeat the whole sentence and keep going. Claude cuts it out.
- **New take after the video is done:** "Ni-record ko ulit, gamitin mo yung bago: [file]" re-times the video
  instead of rebuilding it.
- **TikTok version afterwards:** "Gawan mo ng portrait version para sa TikTok."
