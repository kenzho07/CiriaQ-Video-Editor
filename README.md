# 🎬 CiriaQ Video Editor

Isang **Claude Code skill** na ginagawang pro-level na video ang raw recording mo, para sa **TikTok, Reels at Shorts (9:16)**. Libre at lokal na tools lang ang gamit nito (FFmpeg, Python, Chrome), kaya **walang bayad na API** na kailangan. Puwede pa itong gumawa ng **talking explainer**: isang cartoon mascot na nagsasalita at nagli-lip sync sa sarili mong boses.

**Gawa ng CiriaQ Technologies.**

---

## 📸 Mga halimbawang output

### 🔥 HYPE MODE: mascot na umaarte
May 14 na mood ang mascot. Bawat isa ay may sariling ekspresyon, malaking galaw, comic effect at cartoon na tunog, at tumatama ito sa mismong salita. May pulang captions din sa tabi niya.

![Mga ekspresyon sa Hype Mode](templates/hype-mode/look.png)

### 💼 PRO MODE: pang-business na itsura
Kalmado ang mascot, malinis ang background, at kusang gumuguhit ang mga chart. Sabihin lang ang "PRO MODE" sa prompt.

![Itsura ng PRO MODE](templates/pro-mode/look.png)

### 🛒 AFFILIATE PRO: video para sa product mo
Ibigay ang mga photo, description at link ng product, at sabihin ang "Affiliate Pro". Itinuturo ng mga label ang totoong parte ng product. Nasa caption lang ang link. (Naka-blur ang mga photo sa halimbawang ito.)

![Itsura ng AFFILIATE PRO](templates/affiliate-pro/look.png)

### Talking explainer sa 9:16 (TikTok / Reels / Shorts)
Mga frame mula sa *DEVEVOLUTIONIST*, isang 3-minutong explainer na buong ginawa ng skill na ito. Ang mascot ay nagsasalita at nag-iiba ng pose ayon sa sinasabi, at sumasabay ang mga animation sa bawat salita.

![9:16 talking explainer frames](docs/video-9x16-frames.jpg)

### Talking explainer sa 16:9 (YouTube)
![16:9 talking explainer frames](docs/talking-explainer-frames.jpg)

### Awtomatikong cover at thumbnail
Pagkatapos ng bawat video, kusang gumagawa ang skill ng cover. Makikita agad ng viewer kung tungkol saan ang video kahit hindi pa ito binubuksan.

| 9:16 cover (TikTok/Reels) | 16:9 thumbnail (YouTube) |
|---|---|
| <img src="docs/cover-9x16.jpg" width="270"> | <img src="docs/thumbnail-16x9.jpg" width="480"> |

### Awtomatikong social caption + 7 hashtags
```
Developer ka pa ba, o naiiwan ka na ng AI? 🤔
Hindi kalaban ang AI. Ang tunay na threat ay ang ayaw matuto.
Don't compete with the evolution. Become the evolution. Maging DEVEVOLUTIONIST ka. 🚀

#Devevolutionist #AIforDevelopers #SoftwareDevelopment #Programming #TechTips #FilipinoDeveloper #HeartcodedTutorial
```

---

## ✨ Ano ang kaya nito

| Kategorya | Mga kaya |
|---|---|
| 🎙️ **Studio Voice** | Noise cancellation at equalizer: inaalis ang ugong at hangin, dinadagdagan ng bass, linaw at treble ang boses kahit mura ang mic |
| 🔀 **Voice Switch** | May recording ka? Boses mo ang gagamitin. Script lang? ElevenLabs ang magbabasa. Kusa itong lumilipat (opsyonal, may bayad ang ElevenLabs) |
| 🖼️ **PHOTO STORY** | Script + sarili mong mga larawan. Lalabas ang bawat larawan habang binabanggit ang linya nito, may mascot o wala |
| 🎨 **SCENE ART** | Script lang, walang larawan? Iguguhit ni Claude ang 3-4 na larawan mula sa script. Libre, walang AI image service |
| ✂️ **Pag-cut** | Tinatanggal ang dead air, silence at mga pause; jump cuts; hook sa unang 1–3 segundo |
| 💬 **Captions** | Word-by-word, animated, sa Tagalog, English o Taglish (faster-whisper, offline) |
| 🎞️ **Effects** | Punch-in zoom, camera shake, speed ramp, flash, whip at glitch transitions, beat-synced cuts |
| 🎨 **Kulay** | Color grade, LUT, cinematic, teal-orange, film grain, vignette |
| 🎵 **Audio** | Sariling background music na walang copyright, 28 SFX, voice cleanup, ducking, -14 LUFS |
| 🧑‍🏫 **Talking explainer** | Mascot na may lip sync (6 na hugis ng bibig), kumukurap, nagpo-pose, may kinetic text at sarili mong brand |
| 🔥 **Hype Mode** | 14 na mood ng mascot: gulat, pagod, galit, idea, panalo at iba pa, may kasamang galaw, effect at tunog |
| 💼 **PRO MODE** | Pang-business: kalmadong mascot, malinis na itsura, charts at dashboard, walang cartoon effects |
| 🛒 **AFFILIATE PRO** | Product video mula sa mga photo at link: madilim na tech look, mga label sa parte ng product, specs at tapat na hatol |
| 🔴 **Pulang captions** | Kusang naiiba ang kulay at lumalaki ang salitang binibigkas, sa tabi ng mascot |
| 📱 **Format** | **9:16 (1080×1920) ang default.** 16:9 o 1:1 kapag hiningi mo |
| 🖼️ **Cover** | Awtomatikong 9:16 cover (o 16:9 thumbnail), may 3 pagpipilian sa talking explainer, at sariling folder bawat video |
| 📝 **Caption** | Awtomatikong maikling caption at eksaktong 7 hashtags |

**Bawat tapos na video ay laging may tatlong output:**
1. 🎬 ang video
2. 🖼️ ang 9:16 cover
3. 📝 ang caption + 7 tags

---

## 🧰 Mga kailangan

| Tool | Para saan | Install (Windows) |
|---|---|---|
| [Claude Code](https://claude.com/claude-code) | Dito tumatakbo ang skill | Desktop app o `npm install -g @anthropic-ai/claude-code` |
| [FFmpeg](https://ffmpeg.org) 6+ | Pag-edit ng video at audio | `winget install Gyan.FFmpeg` |
| Python 3.10+ | Mga script sa `scripts/` | [python.org](https://python.org) |
| Node.js 20+ | Talking explainer | [nodejs.org](https://nodejs.org) |
| Google Chrome | Pag-render ng cover at explainer | [google.com/chrome](https://google.com/chrome) |
| Mga Python package | Captions, audio, cover at mascot | `python -m pip install faster-whisper numpy pillow scipy` |

> 💡 **Naka-Python 3.15 ka?** Hindi pa kaya ang command sa itaas (matagal ito bago pumalya). Ito ang patakbuhin, sunod-sunod:
> 1. `python -m pip install --no-deps faster-whisper`
> 2. `python -m pip install ctranslate2 huggingface-hub tokenizers av tqdm numpy pillow scipy`

---

## 📥 Install

**1. I-clone ang repo sa Claude skills folder mo:**

Windows (PowerShell):
```powershell
git clone https://github.com/kenzho07/CiriaQ-Video-Editor "$env:USERPROFILE\.claude\skills\ciriaq-video-editor"
```
Mac / Linux:
```bash
git clone https://github.com/kenzho07/CiriaQ-Video-Editor ~/.claude/skills/ciriaq-video-editor
```

**2. Gumawa ng workspace folder para sa mga video mo** (halimbawa `C:\Videos`):
```
C:\Videos\
├── raw\         ← dito mo ilalagay ang raw video, MP3, music (hindi ito gagalawin)
├── output\      ← dito lalabas ang mga tapos na video
└── thumbnail\   ← dito lalabas ang mga cover at caption (isang folder bawat video)
```

**3. Buksan ang Claude Code sa workspace folder na iyon.** Kusang naglo-load ang skill kapag may sinabi kang tungkol sa video.

**4. (Opsyonal) Subukan kung gumagana.** Dapat lumabas ang `selftest ok` sa bawat isa:
```powershell
python "$HOME/.claude/skills/ciriaq-video-editor/scripts/jumpcut.py" --selftest
python "$HOME/.claude/skills/ciriaq-video-editor/scripts/featured.py" --selftest
```

**5. (Para sa talking explainer lang):**
```powershell
node "$HOME/.claude/skills/ciriaq-video-editor/explainer/explainer-kit/scripts/setup-check.mjs"
```
Sasabihin nito kung may kulang pa at kung anong command ang mag-i-install.
Kailangan mo rin ng **sarili mong mascot**. Sundin ang [`CiriaQ-mascot-prompts.md`](CiriaQ-mascot-prompts.md) (gagawin sa ChatGPT, mga 15 minuto).

---

## 🚀 Paano gamitin: mga prompt na puwede mong i-copy

Hindi mo kailangang tandaan ang mga command. **Kausapin mo lang si Claude.** Banggitin ang "CiriaQ Video Editor" para siguradong ito ang gagamitin.

### 1. Mabilis na edit ng video
```
Gamit ang CiriaQ Video Editor, i-edit mo ang raw/video1.mp4 para sa TikTok.
```
Tatanggalin nito ang dead air, lalagyan ng captions, effects, music at SFX, tapos gagawa ng cover at caption.

### 2. Edit na may partikular na style
```
Gamit ang CiriaQ Video Editor, gawin mong Hormozi-style viral edit ang raw/vlog.mp4.
Taglish captions, upbeat na music, maraming SFX.
Ipakita muna ang cut list bago mag-render.
```
**Mga style na puwede:** Talking-head viral (Hormozi) · Velocity/beat edit · Cinematic/travel · Vlog/lifestyle · Gaming/meme · Product/promo

### 3. Buong edit, house style (pinakamaganda ang resulta)
Gamitin ang handang prompt sa [`prompts/MASTER-PROMPT.md`](prompts/MASTER-PROMPT.md). Punan ang mga `[...]` at i-paste kay Claude.

### 4. Talking explainer (walang video, boses lang)
Gamitin ang [`prompts/TALKING-EXPLAINER-PROMPT.md`](prompts/TALKING-EXPLAINER-PROMPT.md):
```
Gamit ang CiriaQ Video Editor, gawan mo ako ng talking explainer.

Topic: Paano gumawa ng Gmail account
Audience: mga nagsisimula pa lang sa computer
Main message: Kaya mong gumawa ng sariling Gmail sa loob ng 5 minuto
Uri: step-by-step tutorial
Haba: 60-90 seconds
Format: 9:16 TikTok/Reels/Shorts
Voiceover: automatic (may recording sa raw/ = boses ko; script ang nasa prompt = ElevenLabs)

Ipakita muna ang script, tapos ang storyboard bago mag-build.
```
**Ang daloy:**
1. Isusulat ni Claude ang script
2. I-record mo ang boses mo at ilagay ang MP3 sa `raw/` (o hayaan ang ElevenLabs, tingnan ang Voice Switch sa ibaba)
3. Pagagandahin ni Claude ang boses (Studio Voice) at tatanggalin ang dead air
4. Storyboard, na aaprubahan mo
5. Build at render
6. Cover + caption

#### 🖼️ PHOTO STORY: script + larawan

1. Ilagay ang mga larawan sa `raw/<Video Title>/` bilang `1.jpg`, `2.jpg`, `3.jpg`
2. I-paste ang script na may parehong numero. Kopyahin ang form sa [`prompts/PHOTO-STORY-PROMPT.md`](prompts/PHOTO-STORY-PROMPT.md)
3. Kasama ang mascot. Sabihin ang "walang mascot" kung larawan lang ang gusto mo

#### 🔀 Voice Switch: boses mo o ElevenLabs
| Ang ibinigay mo | Ang babasa |
|---|---|
| Recording sa `raw/` | Boses mo (OFF ang ElevenLabs) |
| Script sa prompt | ElevenLabs (ON) |
| Pareho | Boses mo |

Isang beses lang ang setup ng ElevenLabs, at kailangan ng sarili mong account at voice ID:
```powershell
python "$HOME\.claude\skills\ciriaq-video-editor\scripts\elevenlabs.py" --setup
```
Nasa computer mo lang ang API key. **Huwag itong i-paste sa chat.** Ipapakita muna ni Claude ang script at ang credits na kailangan bago gumastos.

### 5. Iba pang magagamit na prompt
| Gusto mo | I-prompt |
|---|---|
| Captions lang | `Lagyan mo ng Taglish word-by-word captions ang raw/clip.mp4` |
| Pagandahin ang boses | `Lagyan mo ng Studio Voice ang raw/take.mp3` |
| Tanggalin ang dead air | `Tanggalin mo ang lahat ng pause at dead air sa raw/take.mp3` |
| Gawing 9:16 ang 16:9 | `Gawin mong 9:16 ang output/video.mp4 para sa Reels` |
| Cover lang | `Gawan mo ng 9:16 cover ang output/video.mp4` |
| Caption at tags lang | `Gawan mo ng maikling caption at 7 tags ang video na ito` |
| Background music | `Gawan mo ng corporate na background music, 60 segundo` |
| Color grade | `Lagyan mo ng cinematic teal-orange grade ang raw/travel.mp4` |
| Sariling mascot | Sundin ang [`CiriaQ-mascot-prompts.md`](CiriaQ-mascot-prompts.md), tapos: `Gawin mong talking mascot ang mascot/poses.png, faces.png at fx.png` |
| Brand profile | `I-setup natin ang profile ko para sa talking explainer` (logo, kulay, CTA) |
| YouTube na format | `I-edit mo ang raw/video.mp4 para sa YouTube 16:9` |

### 💡 Mga tip para sa magandang resulta
- **Sabihin ang "Ipakita muna ang plano bago mag-render"** para ma-review mo bago maubos ang oras.
- **60–90 segundo** ang pinakamainam na haba para sa Reels at TikTok. Mas mabilis din itong gawin at mas tipid sa usage.
- **Malinaw na recording = magandang captions.** Mag-record sa tahimik na lugar.
- **Music:** gumagawa ang skill ng sariling music. Kung may gusto kang kanta, gamitin lang ang **royalty-free** (YouTube Audio Library, Pixabay). Hindi gagamit ang skill ng copyrighted na music.

---

## 🧩 Lahat ng tool sa loob ng skill

Kusang ginagamit ni Claude ang mga ito. Nakalista sila para alam mo ang nasa loob.

### Video at audio (`scripts/`)
| Script | Ginagawa | Halimbawa |
|---|---|---|
| `jumpcut.py` | Tinatanggal ang silence sa video (jump cuts) | `python scripts/jumpcut.py raw/in.mp4 out.mp4` |
| `voice.py` | Studio Voice: noise cancellation, equalizer at pantay na lakas ng boses | `python scripts/voice.py raw/take.mp3 raw/take_studio.mp3` |
| `elevenlabs.py` | Voice Switch: script → boses at oras ng bawat salita (ElevenLabs, may bayad) | `python scripts/elevenlabs.py script.txt labas/` (libre, ipinapakita lang ang credits) |
| `destutter.py` | Hinahanap at tinatanggal ang utal, inulit na linya at mahabang hininga | `python scripts/destutter.py scan raw/take.mp3`, tapos `python scripts/destutter.py cut raw/take.mp3 raw/take_clean.mp3 --drop 12.3-13.0 --max-pause 0.24` |
| `deadair.py` | Tinatanggal ang dead air sa audio recording | `python scripts/deadair.py raw/take.mp3 raw/take_clean.mp3 --dry-run` |
| `captions.py` | Transcription → animated captions (ASS) | `python scripts/captions.py in.mp4 captions.ass --style pop` |
| `music.py` | Sariling background music ayon sa mood | `python scripts/music.py music.wav --duration 60 --mood upbeat` |
| `sfx.py` | Gumagawa ng 28 SFX (whoosh, pop, boing, tada…) | `python scripts/sfx.py --list` |
| `mix.py` | Boses + SFX + music → -14 LUFS | `python scripts/mix.py --voice ... --cues cues.json --music ...` |
| `featured.py` | Cover/thumbnail (`--portrait` para sa 9:16) | tingnan sa ibaba |

**Mga music mood:** `upbeat` · `corporate` · `chill` · `cinematic` · `energetic`

**Halimbawa ng cover:**
```bash
python scripts/featured.py --portrait --out "thumbnail/Pamagat ng Video/video_thumb_9x16.jpg" \
  --hero mascot.png --logo logo.png \
  --hook "Developer ka pa ba<br>sa <b>AI era?</b>" \
  --top DEV --bottom EVOLUTIONIST --from "Manual coder" --to "AI-powered dev"
```

### Talking explainer (`explainer/`)
| Bahagi | Ginagawa |
|---|---|
| `talking-explainer/` | Ang buong proseso: script → storyboard → mga scene → render → mga check |
| `explainer-kit/` | Profile, brand, mascot prep, lip sync fit, transcription, audio master |
| `spatial-film/` | Render engine (HyperFrames), camera, presenter, sync at seam checks |
| `hype.py` | HYPE MODE: isang mood bawat beat (ekspresyon, galaw, effect at tunog) |
| `expressions.py` | Inilalapat ang 8 ekspresyon ng mascot mo sa lahat ng pose |
| `scene.py` | 9 na handang scene template (hero, versus, chat, checklist, end card at iba pa) |
| `affiliate.py` | AFFILIATE PRO: mga eksena ng product video, at ang mascot + product para sa cover |
| `build-captions.py` | Pulang captions na sumasabay sa boses |
| `wordcheck.py` | Hinahanap ang mga salitang mali ang dinig ng transcription |
| `precheck.py` | Tinitingnan bago mag-render kung may natatakpan, bakante o nawawalang tunog |
| `port-portrait.py` | Ginagawang 9:16 ang 16:9 na film |

### Templates at references
| File | Laman |
|---|---|
| `templates/featured-image/` | HTML template ng cover (16:9 at 9:16) |
| `templates/promo-v2/` | House style ng edit (Remotion motion graphics) |
| `templates/pro-mode/` | Halimbawa ng PRO MODE: mga eksena at itsura |
| `templates/affiliate-pro/` | Halimbawa ng AFFILIATE PRO: mga eksena at itsura |
| `templates/hype-mode/` | Halimbawa ng Hype Mode: mga beat, mga scene at itsura |
| `references/recipes.md` | Mga FFmpeg recipe: reframe, zoom, shake, transitions, glitch, color, captions, export |
| `assets/sfx/` | 28 SFX na walang copyright |

---

## 🔗 Mga opsyonal na kasamang skill

Gumagana ang CiriaQ nang mag-isa, pero kaya rin nitong ipasa ang trabaho sa mga ito kung naka-install sila (hiwalay na install, may sariling license):
- **HyperFrames / GSAP:** motion graphics at kinetic titles
- **Remotion:** React-based na motion graphics (may sariling company license)
- **Herk Edit Kit:** `edit-video`, `short-form-edit`, `motion-showreel`
- **Claude YouTube Editor:** `clean-cut`, `packaging`, `thumbnail` (kailangan ng API key ang ilan)

---

## ❓ FAQ

**Kailangan ko bang marunong mag-code?**
Hindi. Kausapin mo lang si Claude sa Taglish o English.

**May bayad ba?**
Libre ang skill. Kailangan mo lang ng Claude subscription para sa Claude Code. Walang ibang bayad na API.

**Ginagalaw ba nito ang orihinal kong video?**
Hindi. Read-only ang `raw/`. Lahat ng output ay nasa `output/` at `thumbnail/`, at hindi ito nag-o-overwrite (`_v2`, `_v3`).

**Paano kung ayaw kong 9:16?**
Sabihin mo lang ang "para sa YouTube 16:9" o "square 1:1".

**Puwede bang bawasan ang Hype Mode?**
Oo. Sabihin mo lang ang "bawasan ang hype" o "walang hype mode". Para sa pang-business na itsura, sabihin ang "PRO MODE".

**Paano ako magkakaroon ng sariling mascot?**
Gawin mo ito sa ChatGPT gamit ang [`CiriaQ-mascot-prompts.md`](CiriaQ-mascot-prompts.md): tatlong prompt (poses, faces at effects), tapos ibigay mo kay Claude ang 3 larawan. Siya na ang bahala sa paghiwa, pagkurap at lip sync. Puwede mo pang gawing cartoon ang sarili mong litrato.

---

## 📜 Credits at license

- **MIT License** © CiriaQ Technologies. Tingnan ang [`LICENSE`](LICENSE).
- Mga open-source na bahagi at ang mga license nila: [`CREDITS.md`](CREDITS.md)

**Built by CiriaQ Technologies with Claude.**
