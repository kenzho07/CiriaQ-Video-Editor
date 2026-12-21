# CiriaQ Master Edit Prompt

Kopyahin ang nasa loob ng box, palitan ang mga `[...]`, at i-paste sa Claude.

**Ang standard:** dapat kapareho ng `output/1_promo_youtube_v2.mp4` ang bawat edit: animated motion graphics, word-by-word captions, background music, at maraming sound effects. Naka-save ang template nito sa skill (`templates/promo-v2/`).

---

```
Gamitin mo ang CiriaQ Video Editor skill para i-edit ang video ko.
Ang output ay dapat KAPAREHO NG STYLE at KALIDAD ng output/1_promo_youtube_v2.mp4.
Gamitin ang template sa skill: templates/promo-v2/ (basahin muna ang README.md doon).

VIDEO: raw/[pangalan-ng-file.mp4]   (kung blank, ilista mo ang laman ng raw/ at tanungin ako)
PLATFORM: TikTok/Reels/Shorts 9:16 (default) [o YouTube 16:9 kung kailangan]
WIKA NG CAPTIONS: [Tagalog | English | Taglish]   (kung blank, auto-detect)
MUSIC: [raw/music.mp3 | gawa ka: upbeat/corporate/chill/cinematic/energetic]   (default: gawa ka, bagay sa mood)
BRAND/PRODUKTO: [pangalan, logo sa raw/ kung meron, website, kulay]   (kung blank, kunin sa sinasabi ko)
DAGDAG NA GUSTO KO: [hal. "mas mabilis ang pacing", "ibang kulay"]

GAWIN MO ITO NANG SUNOD-SUNOD:

1. SURIIN
   - I-probe ang video (haba, resolution, fps, audio level).
   - Kung screen recording (Bandicam/Camera app): i-crop para mawala ang taskbar, buttons at watermark.
   - Mag-transcribe gamit ang faster-whisper "medium" (word timestamps).
   - Tingnan ang video gamit ang contact sheet ng frames, at basahin ang buong transcript.

2. LISTAHAN NG CUTS (ipakita sa akin, hintayin ang approval ko)
   - Dead air: lahat ng tahimik na bahagi, kasama ang simula at dulo (may ~0.05–0.1s na hinga).
   - Mga mali: utal, ulit-ulit, retakes (ang huling maayos na take ang itira), filler, at "teka, ulitin ko".
   - Mga salitang mukhang mali ang narinig o mali ang pagkakasabi: itanong sa akin, at itama sa captions.
   - Table: oras, ano ang sinabi, ano ang gagawin, bakit.

3. ANIMATION PLAN (ipakita sa akin, hintayin ang approval ko)
   Gamitin ang parehong mga element ng v2, na naka-sync sa mismong salita:
   - HOOK (0–3s): malaking dilaw na text na "slam" + flash + zoom punch, tapos tanong na may "shake".
   - TITLE REVEAL: kapag binanggit ang brand o topic, madilim na overlay + malaking pangalan + gradient pill, may glow.
   - TOP TAG: maliit na label sa kaliwang itaas (brand + tagline), habang nagpapaliwanag.
   - LISTAHAN: glass panel sa kanan, may berdeng ✓ na lumalabas sa bawat item kasabay ng pagbanggit.
   - FEATURES/BENEFITS: icon cards sa kanang panel, sunod-sunod na lumalabas.
   - NUMERO/PROGRESS: animated chart (tumataas ang bars, pula ang mahina, berde kapag umayos, may score counter).
   - EMOSYONAL NA BAHAGI: mabagal na push-in zoom + malalaking keyword pops (isang salita bawat isa).
   - BUILD-UP: centered title na may underline na gumuguhit.
   - CTA END CARD: madilim na gradient, logo/pangalan, dilaw na pill button, at tagline.
   - OUTRO: "SEE YA!" + 👋, tapos fade to black.
   - Sa buong video: alternating punch-in zoom (100%/110%) sa bawat jump cut, at iisang grade (contrast +8%, saturation +18%, soft vignette).
   - Design: Montserrat font; dilaw #FFD60A, asul #3B82FF→lila #7C3AED, berde #2EE59D, pula #FF4D5E; madilim na glass panels.
   - Mga 1 animated beat bawat 5 segundo. Huwag tatakpan ang mukha maliban sa title reveal at CTA.
   - Table: oras, sinasabi, animation, bakit.

4. CAPTIONS
   - Word-by-word: 1–3 salita bawat linya, at puputulin sa kuwit o tuldok.
   - Montserrat Black, UPPERCASE, makapal na itim na outline. DILAW at bahagyang lumalaki ang salitang binibigkas, at may pop animation ang bawat bagong linya.
   - Nasa ibabang gitna. Itago kapag may malaking text na pareho ang sinasabi (hook, title, CTA).
   - Itama ang spelling ng brand, pangalan at Taglish na salita.

5. BUOD BAGO MAG-RENDER
   - Mag-render ng ~12 test stills, pagsamahin sa isang contact sheet, at tingnan mo mismo. Ayusin muna ang anumang mali (nag-o-overlap na text, natatakpang label).

6. AUDIO (kasama palagi, hindi optional)
   - Boses: bawas ingay, compressor, -14 LUFS.
   - Background music: track ko sa raw/, o original na royalty-free na gawa mo na bagay sa mood. Nasa ilalim ng boses (ducked ~-25 LUFS), humihina kapag nagsasalita ako, at may EQ dip para hindi umagaw sa boses. May fade in at out.
   - SFX, mga 0.8 bawat segundo (mga 40+ sa 1 minuto):
     boom + riser + sparkle sa hook, title at CTA · whoosh sa bawat panel na pumapasok ·
     ding sa bawat item sa listahan · pop sa bawat card · bloop sa chart · error sa "mahina" ·
     chime sa "umayos" · thud + swish sa keyword pops · glitch sa tech na moment ·
     swish sa bawat jump cut · pop sa outro.
   - I-mix gamit ang scripts/mix.py, at siguraduhing "ok" ang music level na ipi-print nito.

7. EXPORT AT THUMBNAIL
   - output/<pangalan>_<style>_<platform>.mp4: 1080p, 30fps, yuv420p (tv range), H.264 CRF 17, AAC 256k, -14 LUFS, faststart.
   - Huwag i-overwrite; gumamit ng _v2, _v3.
   - 9:16 cover sa thumbnail/ (scripts/featured.py --portrait): hook question, malaking keyword, at "dati → ngayon" strip, para maintindihan agad ang video.
   - Maikling social caption (3 linya max, Taglish) + eksaktong 7 hashtags sa thumbnail/<pangalan>_caption.txt.

8. QC (bago mo sabihing tapos)
   - 6 na frame mula sa final video na titingnan mo mismo, at spectrogram ng audio (kita ang SFX, nasa ibabaw ang boses).
   - -14 LUFS, peak ≤ -1 dB, sync ang captions, walang natatakpang mukha o text.
   - Buod: dating haba → bagong haba, ilang cut, mga animation, ilang SFX, music mood, at nasaan ang mga file.

MGA PATAKARAN:
- Huwag galawin o burahin ang anumang file sa raw/.
- Libreng local tools lang (FFmpeg, faster-whisper, Remotion). Sabihan mo ako bago gumamit ng anumang may bayad na API.
- Huminto at magtanong lang sa step 2 (cuts) at step 3 (animation plan). Tuloy-tuloy ka sa iba.
- Huwag burahin ang .work/ nang hindi ako tinatanong.
```

---

## Mabilisang bersyon (kung nagmamadali)

```
Gamit ang CiriaQ Video Editor at ang template na templates/promo-v2: i-edit ang raw/[file.mp4]
para sa TikTok/Reels 9:16, kapareho ng style ng output/1_promo_youtube_v2.mp4.
Tanggalin ang dead air at lahat ng mali, lagyan ng animated motion graphics na naka-sync sa sinasabi,
word-by-word captions sa [Tagalog/English/Taglish], background music, at maraming SFX (~0.8 bawat segundo).
I-export sa output/, tapos gumawa ng 9:16 cover at maikling caption + 7 tags.
Ipakita muna sa akin ang listahan ng cuts at animation plan bago mag-render.
```
