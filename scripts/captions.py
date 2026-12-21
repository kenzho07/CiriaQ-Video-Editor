"""Transcribe speech and write trending-style captions (.ass for burn-in, or .srt).

usage: python captions.py in.mp4 captions.ass [--style pop|clean|karaoke] [--words 3]
                          [--model small] [--lang tl] [--size 1080x1920] [--format ass|srt]
       python captions.py --selftest
needs: pip install faster-whisper   (burn in with: ffmpeg -i in.mp4 -vf "ass=captions.ass" out.mp4)
"""
import argparse
import sys

STYLES = {
    # name: (font, size as fraction of height, primary, active, y-alignment, margin_v fraction, words default)
    "pop": ("Arial Black", 0.055, "&H00FFFFFF", "&H0000E5FF", 5, 0.0, 3),
    "clean": ("Arial", 0.035, "&H00FFFFFF", "&H00FFFFFF", 2, 0.12, 5),
    "karaoke": ("Arial Black", 0.045, "&H00FFFFFF", "&H0000E5FF", 2, 0.2, 4),
}


def ts_ass(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ts_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def group_words(words, n, max_gap=0.6):
    """Split [(start,end,text)] into lines of <= n words, breaking on pauses and sentence ends."""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= n or w[0] - cur[-1][1] > max_gap or cur[-1][2][-1:] in ".?!"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def esc(text):
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def ass_events(groups, style, active):
    ev = []
    for g in groups:
        end = g[-1][1]
        if style == "clean":
            ev.append((g[0][0], end, " ".join(esc(w[2]) for w in g)))
            continue
        if style == "karaoke":
            parts = [f"{{\\k{max(1, round((w[1] - w[0]) * 100))}}}{esc(w[2])} " for w in g]
            ev.append((g[0][0], end, "".join(parts).rstrip()))
            continue
        g = [(x[0], x[1], x[2].upper()) for x in g]
        for i, w in enumerate(g):  # pop: one event per word, active word coloured, line pops in
            w_end = g[i + 1][0] if i + 1 < len(g) else end
            text = " ".join(
                f"{{\\c{active}\\fscx110\\fscy110}}{esc(x[2])}{{\\r}}" if j == i else esc(x[2])
                for j, x in enumerate(g))
            pop = "{\\fscx85\\fscy85\\t(0,90,\\fscx100\\fscy100)}" if i == 0 else ""
            ev.append((w[0], w_end, pop + text))
    return ev


def write_ass(path, events, style, w, h):
    font, size, prim, active, align, mv, _ = STYLES[style]
    sec = "&H00FFFFFF" if style != "karaoke" else "&H80FFFFFF"
    prim_k = active if style == "karaoke" else prim  # karaoke: words fill from secondary to primary
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{round(h * size)},{prim_k},{sec},&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{max(3, round(h * size * 0.09))},2,{align},{round(w * 0.08)},{round(w * 0.08)},{round(h * mv)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for s, e, t in events:
            f.write(f"Dialogue: 0,{ts_ass(s)},{ts_ass(e)},Default,,0,0,0,,{t}\n")


def write_srt(path, groups):
    with open(path, "w", encoding="utf-8") as f:
        for i, g in enumerate(groups, 1):
            f.write(f"{i}\n{ts_srt(g[0][0])} --> {ts_srt(g[-1][1])}\n{' '.join(w[2] for w in g)}\n\n")


def transcribe(path, model, lang, device="cpu"):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper missing: pip install faster-whisper")
    # cuda needs cuBLAS/cuDNN 12 DLLs (pip install nvidia-cublas-cu12 nvidia-cudnn-cu12); cpu always works
    m = WhisperModel(model, device=device, compute_type="int8" if device == "cpu" else "float16")
    try:
        import onnxruntime  # noqa: F401  only for the VAD filter; no wheel yet on some new Pythons
        vad = True
    except ImportError:
        vad = False
    # decode with ffmpeg ourselves: avoids PyAV version breakage inside faster-whisper
    import subprocess
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segs, info = m.transcribe(audio, language=lang, word_timestamps=True, vad_filter=vad)
    words = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]
    print(f"language={info.language} words={len(words)}")
    return words


def selftest():
    assert ts_ass(3725.456) == "1:02:05.46"
    assert ts_srt(61.5) == "00:01:01,500"
    ws = [(0, .3, "Hello"), (.3, .6, "there."), (.7, 1, "This"), (1, 1.2, "is"), (1.2, 1.5, "cool"), (3, 3.4, "Next")]
    assert [len(g) for g in group_words(ws, 3)] == [2, 3, 1]
    ev = ass_events(group_words(ws, 3), "pop", "&H0000E5FF")
    assert len(ev) == 6 and ev[0][1] == .3 and "\\t(0,90" in ev[0][2]
    assert ass_events([[(0, .5, "a{b}")]], "karaoke", "")[0][2] == "{\\k50}a(b)"
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("input"); p.add_argument("output")
    p.add_argument("--style", choices=STYLES, default="pop")
    p.add_argument("--words", type=int, help="max words per line (default per style)")
    p.add_argument("--model", default="small", help="tiny/base/small/medium/large-v3 (bigger = better Tagalog)")
    p.add_argument("--lang", default=None, help="e.g. tl, en; omit to auto-detect")
    p.add_argument("--size", default="1080x1920", help="video WxH the captions are drawn for")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--format", choices=["ass", "srt"], default=None)
    a = p.parse_args()
    fmt = a.format or ("srt" if a.output.lower().endswith(".srt") else "ass")
    w, h = map(int, a.size.lower().split("x"))

    groups = group_words(transcribe(a.input, a.model, a.lang, a.device), a.words or STYLES[a.style][6])
    if fmt == "srt":
        write_srt(a.output, groups)
    else:
        write_ass(a.output, ass_events(groups, a.style, STYLES[a.style][3]), a.style, w, h)
    print(f"wrote {a.output} ({len(groups)} lines)")


if __name__ == "__main__":
    main()
