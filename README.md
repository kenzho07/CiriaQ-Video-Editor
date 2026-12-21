# 🎬 CiriaQ Video Editor

Isang **Claude Code skill** na gumagawa ng pro-level na video edit para sa TikTok, Reels at Shorts, gamit lang ang libre at lokal na tools (FFmpeg, Python, Chrome). Gawa ng **Heartcoded Tutorial**.

## Ano ang kaya nito
- ✂️ **Auto-cut ng dead air at silence**, jump cuts
- 💬 **Word-by-word captions** (Tagalog, English, Taglish) gamit ang faster-whisper
- 🎵 **Sariling background music at 15 SFX**, walang copyright
- 🎚️ **Audio mix**: ducking at -14 LUFS
- 🧑‍🏫 **Talking explainer**: cartoon mascot na nagsasalita at nagli-lip sync sa boses mo
- 📱 **9:16 (1080×1920) ang default**
- 🖼️ **Awtomatikong 9:16 cover/thumbnail** pagkatapos ng bawat video
- 📝 **Maikling social caption + 7 hashtags** sa bawat video

## Install
1. I-install ang [Claude Code](https://claude.com/claude-code), [FFmpeg](https://ffmpeg.org), Python 3, Node.js at Google Chrome.
2. I-clone ang repo na ito sa skills folder mo:
   ```
   git clone https://github.com/kenzho07/CiriaQ-Video-Editor "%USERPROFILE%\.claude\skills\ciriaq-video-editor"
   ```
3. Para sa captions: `pip install faster-whisper`
4. Para sa talking explainer: `node explainer/explainer-kit/scripts/setup-check.mjs`. Kailangan mo rin ng mascot: kunin ang demo art sa [brewed-ops/talking-explainer](https://github.com/brewed-ops/talking-explainer) o gumawa ng sarili mo (tingnan ang `explainer/explainer-kit/references/mascot-sheet-prompt.md`).

## Paano gamitin
Buksan ang Claude Code sa folder ng mga video mo (may `raw/`, `output/`, `thumbnail/`) at sabihin:

> Gamit ang CiriaQ Video Editor, i-edit mo ang raw/video.mp4 para sa TikTok.

May mga handang prompt sa `prompts/`:
- `MASTER-PROMPT.md`: para sa pag-edit ng video
- `TALKING-EXPLAINER-PROMPT.md`: para sa talking explainer

Bawat video ay may kasamang tatlong output:
- ang video
- ang 9:16 cover
- ang caption + 7 tags

## Credits at license
- **MIT License**: ang sariling code at mga file ng CiriaQ (tingnan ang `LICENSE`).
- Ang `explainer/` ay hango sa [talking-explainer](https://github.com/brewed-ops/talking-explainer) ni **Kenneth Villar** (MIT). Salamat, Kenneth!
- Buong listahan: [`CREDITS.md`](CREDITS.md)

Built by Heartcoded Tutorial with Claude.
