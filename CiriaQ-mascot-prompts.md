# 🧑‍🎨 CiriaQ Mascot Prompts: gumawa ng sarili mong talking mascot

Kailangan ng talking explainer ng **sarili mong mascot**, isang cartoon character na magsasalita sa video mo. Gagawin mo ito sa **ChatGPT** (o kahit anong image AI na kayang sumunod sa reference image). Si Claude na ang bahala sa paghiwa at sa lip sync.

**Ang kalalabasan:** 9 na pose, 10 expression, 6 na hugis ng bibig para sa lip sync, at 5 maliliit na effect.

---

## 📋 Buod ng proseso

| Hakbang | Saan | Gaano katagal |
|---|---|---|
| 0. Gumawa o pumili ng reference image ng character mo | ChatGPT | 5 min |
| 1. Pose sheet (9 na pose) | ChatGPT, **parehong chat** | 2 min |
| 2. Face sheet (expressions + mga bibig) | ChatGPT, **parehong chat** | 2 min |
| 3. Effects sheet (5 effect) | ChatGPT, **parehong chat** | 1 min |
| 4. Ibigay ang 3 larawan kay Claude | Claude Code | 5–10 min |

> ⚠️ **Mahalaga:** gawin ang Prompt 1, 2 at 3 sa **iisang ChatGPT chat**, para pareho ang mukha at style sa lahat ng sheet. Huwag pagsamahin sa isang malaking larawan, dahil bababa ang kalidad at magbabago ang mukha.

---

## Hakbang 0: Ang reference image ng character mo

**Kung may cartoon ka na ng sarili mo o ng brand mo,** gamitin mo na iyon at lumaktaw sa Hakbang 1.

**Kung gusto mong gawing cartoon ang sarili mong litrato,** i-attach ang malinaw na litrato mo (nakaharap, maliwanag) sa bagong ChatGPT chat at i-paste ito:

```
Turn the person in the attached photo into a friendly 2D cartoon mascot for a YouTube/TikTok explainer channel.
Keep their recognizable features: face shape, hairstyle, glasses (if any), skin tone.
Style: clean flat cartoon, bold smooth outlines, flat colors with one soft shadow tone, big friendly eyes.
Full body, standing, front-facing, arms relaxed, neutral friendly smile.
Solid flat pure white (#FFFFFF) background. No text.
```

Ulitin hanggang magustuhan mo. **I-download ang final na larawan.** Ito ang reference mo.

---

## Hakbang 1: Pose sheet (i-attach ang reference image)

**Bago i-send:** palitan ang `[ILARAWAN ANG CHARACTER MO]` ng detalye ng character mo: style, kulay ng buhok, salamin, damit, katawan at ugali.

*Halimbawa:* `flat cartoon style, bold black outlines, short black spiky hair, rectangular glasses, warm tan skin, light grey polo shirt with a small logo on the chest, dark navy pants, white sneakers, friendly and confident personality`

```
Using the attached character as the exact reference, create a character pose sheet for an animated explainer video.

KEEP IDENTICAL TO THE REFERENCE: [ILARAWAN ANG CHARACTER MO]. Same proportions, same face, same colors and same outline weight in every cell.

Full body in every pose.

IMPORTANT: the HEAD faces the viewer straight on (front-facing) in EVERY pose, even when the body turns. Eyes look at the viewer.

LAYOUT: a 3x3 grid, 9 poses, square image. Every pose at the same scale: same character height and same head size in every cell, feet on the same baseline. Wide empty gutters between cells; nothing touching or overlapping.

POSES (left to right, top to bottom):
1. Idle - standing relaxed, arms at sides, friendly neutral face
2. Wave - one hand raised in a friendly wave, smile
3. Point - one arm extended pointing to the side, explaining
4. Thumbs up - one thumbs up, happy confident smile
5. Celebrate - both fists raised, proud happy face
6. Walk - mid-stride walking, head still facing the viewer
7. Think - one hand on chin, eyes looking up, thinking
8. Sit - sitting on an invisible seat, relaxed
9. Present - one open palm held out to the side as if presenting a slide

BACKGROUND: solid flat pure white (#FFFFFF) across the whole image. No checkerboard, no transparency pattern, no floor, no shadows, no gradient.

NO text, labels, numbers, titles, borders or frames anywhere in the image.
```

✅ **I-check:**
- Nakaharap ba ang **ulo** sa lahat ng 9 na pose?
- Pareho ba ang laki ng lahat?
- Walang text?

Kung hindi, sabihin sa ChatGPT ang mali (hal. *"pose 6: make the head face the viewer"*) at ipa-ulit.

---

## Hakbang 2: Face sheet, expressions at mga bibig (parehong chat)

```
Same character, same style. Now a head-and-shoulders expression sheet: a 4x4 grid, 16 heads, square image. Every head the same size, the same front-facing angle and the same position in its cell. Wide gutters, nothing touching.

Rows 1-2, expressions:
1. Neutral (friendly, mouth closed)
2. Blink (eyes fully closed, otherwise identical to Neutral)
3. Happy (closed-mouth smile)
4. Wide (eyes open wider, surprised)
5. Thinking (eyes looking up and to the side)
6. Focused (eyes slightly narrowed, determined)
7. Wink (one eye closed, small smirk)
8. Concerned (brows tilted up, small frown)
9. Sleepy (eyes almost shut)
10. Sparkle (bright impressed eyes, small open smile)

Rows 3-4, talking mouth shapes. All with the Neutral face; ONLY the mouth changes:
11. Mouth closed (M, B, P)
12. Mouth slightly open (rest between words)
13. Mouth open (A)
14. Mouth wide (E, teeth showing)
15. Mouth round (O, U)
16. Top teeth on lower lip (F, V)

Solid flat pure white (#FFFFFF) background, no checkerboard, no shadows. NO text or labels anywhere.
```

✅ **I-check:**
- Sa mga ulo 11–16, **bibig lang** ba ang nagbabago?
- Talagang nakapikit ba ang ulo 2 (blink)?

Ito ang pinagbabatayan ng lip sync, kaya dapat tama.

---

## Hakbang 3: Effects sheet (parehong chat)

Puwede mong palitan ang mga effect ng bagay na bagay sa brand mo.

```
Same outline style and line weight. A single row of 5 small effect stickers, landscape image, evenly spaced with wide gaps, nothing touching:
1. Steam - three wavy steam curls
2. Sparkle burst - a small cluster of 4-point sparkles
3. Ring - a loose circular stain or ring mark
4. Question mark - a question mark inside a small thought bubble
5. Confetti - a small burst of colorful paper confetti

Solid flat pure white (#FFFFFF) background, no checkerboard, no shadows. NO text or labels.
```

---

## Hakbang 4: Ipagawa kay Claude ang talking mascot

1. I-download ang 3 larawan at ilagay sa isang folder, halimbawa `mascot/`:
   - `poses.png`
   - `faces.png`
   - `fx.png`
2. Buksan ang Claude Code at i-paste ito:

```
Gamit ang CiriaQ Video Editor, gawin mong talking mascot ang mga sheet ko:
mascot/poses.png, mascot/faces.png at mascot/fx.png.
Hiwain mo, i-fit ang blink at lip sync, tapos ipakita mo sa akin ang review images.
```

Ang gagawin ni Claude:
- **Hihiwain ang mga sheet** at ilalagay ang mga ito sa `~/.talking-explainer/profile/mascot-talking/`
- **I-fi-fit ang pagkurap** (blink) at ang **6 na hugis ng bibig** (lip sync)
- **Ipapakita sa iyo ang mga review image.** Dapat malinis ang bawat sprite, nakapikit ang mga blink, at nakaupo nang maayos ang bibig sa mukha.

Kapag okay na, **awtomatiko na itong gagamitin** sa bawat talking explainer mo.

<details>
<summary>Para sa advanced users: ang mga command na pinapatakbo ni Claude</summary>

```bash
S=~/.claude/skills/ciriaq-video-editor/explainer
python $S/explainer-kit/scripts/cut-sheet.py --poses poses.png --faces faces.png --fx fx.png ~/.talking-explainer/profile/mascot-talking
python $S/spatial-film/scripts/blink-fit.py ~/.talking-explainer/profile/mascot-talking --band 0.36,0.57
python $S/explainer-kit/scripts/mouth-fit.py ~/.talking-explainer/profile/mascot-talking --band 0.36,0.57
```
- Kailangan ng blink-fit ang `torch`: `pip install torch`
- Kung pumalya ang fit, subukan ang `--scales 0.22,0.95 --min-score 0.6` sa blink-fit at `--min-score 0.6` sa mouth-fit.
- Kung iba ang hugis ng mukha, palitan ang `--band` (ang posisyon ng mata bilang bahagi ng taas ng mukha). Gamitin ang parehong value sa blink-fit at mouth-fit.

</details>

---

## 🛠️ Kapag may problema

| Problema | Solusyon |
|---|---|
| May checkerboard na background | Ipa-ulit: *"solid flat pure white background, no checkerboard"* |
| May text o numero sa larawan | Ipa-ulit: *"remove all text and numbers"* |
| Iba-iba ang laki ng character | Ipa-ulit: *"same height and same head size in every cell"* |
| Nagdidikit ang mga pose | Ipa-ulit: *"wider gutters, nothing touching"* |
| Pumalya ang lip sync fit | Siguraduhing **nakaharap ang ulo** sa lahat ng pose. Ang nakatagilid na ulo ang madalas na dahilan. |
| Iba ang mukha sa face sheet | Gawin sa **parehong chat** at i-attach ulit ang reference image |

---

*Bahagi ng [CiriaQ Video Editor](README.md). Gawa ng CiriaQ Technologies.*
