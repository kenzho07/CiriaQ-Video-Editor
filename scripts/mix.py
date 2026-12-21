"""Mix voice + timed sound effects + ducked background music, then normalize to -14 LUFS.

usage: python mix.py --voice VOICE.(mp4|wav) --out OUT.(m4a|wav|mp4) [--cues cues.json] [--sfx-dir DIR]
                     [--music music.wav] [--music-lufs -26] [--video VIDEO.mp4]
       python mix.py --selftest

cues.json: [{"t": 1.25, "sfx": "whoosh", "gain": 0.8}, ...]   (t in seconds, gain linear, default 0.7)
--video: copy that file's video stream into OUT (OUT must be .mp4). Without it OUT is audio only.
The music is level-matched to --music-lufs, EQ'd away from the voice (cut under 40 Hz, -6 dB at 2.5 kHz),
ducked by the voice (sidechain), faded in/out, and looped if shorter than the voice.
"""
import argparse
import json
import os
import subprocess
import sys

DEFAULT_SFX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")
FMT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"


# gentle ducking: talking-head voice is near-continuous, so hard ducking would bury the music entirely
DUCK = "sidechaincompress=threshold=0.1:ratio=2:attack=40:release=500:makeup=1"


def music_chain(lufs):
    return f"highpass=f=40,equalizer=f=2500:t=q:w=1.2:g=-6,loudnorm=I={lufs}:TP=-4:LRA=7"


def bed_level(voice, music, lufs, dur):
    """integrated loudness of the ducked music alone (voice is about -14 LUFS after the final normalize)."""
    fc = f"[0:a]{FMT}[key];[1:a]{FMT},{music_chain(lufs)}[m0];[m0][key]{DUCK},ebur128"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", voice, "-stream_loop", "-1", "-i", music,
                        "-filter_complex", fc, "-t", f"{dur:.2f}", "-f", "null", "-"], capture_output=True, text=True)
    vals = [ln.split()[1] for ln in r.stderr.splitlines() if ln.strip().startswith("I:")]
    return float(vals[-1]) if vals else float("nan")


def build_filter(cues, sfx_files, has_music, duration, music_lufs=-23.0):
    """Return (filter_complex, input_order). Input 0 is the voice, 1 the music (if any), then sfx files."""
    first_sfx = 2 if has_music else 1
    used = sorted({c["sfx"] for c in cues})
    idx = {name: first_sfx + i for i, name in enumerate(used)}
    parts = [f"[0:a]{FMT},asplit=2[voice][key]"]
    counts = {n: sum(1 for c in cues if c["sfx"] == n) for n in used}
    for n in used:
        outs = "".join(f"[{n}_{k}]" for k in range(counts[n]))
        parts.append(f"[{idx[n]}:a]{FMT},asplit={counts[n]}{outs}" if counts[n] > 1 else f"[{idx[n]}:a]{FMT}[{n}_0]")
    seen, labels = {n: 0 for n in used}, []
    for i, c in enumerate(cues):
        k = seen[c["sfx"]]; seen[c["sfx"]] += 1
        ms = max(0, int(round(c["t"] * 1000)))
        parts.append(f"[{c['sfx']}_{k}]adelay={ms}:all=1,volume={c.get('gain', 0.7):.3f}[c{i}]")
        labels.append(f"[c{i}]")
    if labels:
        parts.append(f"[voice]{''.join(labels)}amix=inputs={len(labels) + 1}:normalize=0:duration=first[vs]")
    else:
        parts.append("[voice]anull[vs]")
    if has_music:
        fade_out = max(0.0, duration - 2.5)
        parts.append(f"[1:a]{FMT},{music_chain(music_lufs)},afade=t=in:d=1.5,afade=t=out:st={fade_out:.2f}:d=2.5[m0]")
        parts.append(f"[m0][key]{DUCK}[music]")
        parts.append("[vs][music]amix=inputs=2:normalize=0:duration=first[mix]")
    else:
        parts.append("[key]anullsink"); parts.append("[vs]anull[mix]")
    parts.append("[mix]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
    return ";".join(parts), used


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def selftest():
    cues = [{"t": 1.0, "sfx": "pop"}, {"t": 2.5, "sfx": "whoosh", "gain": 0.9}, {"t": 3.0, "sfx": "pop", "gain": 0.4}]
    fc, used = build_filter(cues, {}, True, 10)
    assert used == ["pop", "whoosh"]
    assert "[2:a]" in fc and "[3:a]" in fc and "asplit=2[pop_0][pop_1]" in fc
    assert "adelay=2500:all=1,volume=0.900" in fc and "amix=inputs=4" in fc
    assert "sidechaincompress" in fc and "afade=t=out:st=7.50" in fc
    fc2, _ = build_filter([], {}, False, 5)
    assert "anull[mix]" in fc2 and "amix" not in fc2
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    p = argparse.ArgumentParser()
    p.add_argument("--voice", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cues")
    p.add_argument("--sfx-dir", default=DEFAULT_SFX)
    p.add_argument("--music")
    p.add_argument("--music-lufs", type=float, default=-23.0, help="music level before ducking (-26 subtle .. -20 present)")
    p.add_argument("--video")
    a = p.parse_args()

    cues = json.load(open(a.cues, encoding="utf-8")) if a.cues else []
    for c in cues:
        if not os.path.exists(os.path.join(a.sfx_dir, c["sfx"] + ".wav")):
            sys.exit(f"missing sfx: {c['sfx']}.wav in {a.sfx_dir} (run sfx.py first)")
    dur = probe_duration(a.voice)
    fc, used = build_filter(cues, {}, bool(a.music), dur, a.music_lufs)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", a.voice]
    if a.music:
        cmd += ["-stream_loop", "-1", "-i", a.music]
    for n in used:
        cmd += ["-i", os.path.join(a.sfx_dir, n + ".wav")]
    if a.video:
        cmd += ["-i", a.video]
        vid = 1 + bool(a.music) + len(used)
        cmd += ["-filter_complex", fc, "-map", f"{vid}:v:0", "-map", "[out]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", a.out]
    else:
        codec = ["-c:a", "aac", "-b:a", "256k"] if a.out.lower().endswith((".m4a", ".mp4")) else ["-c:a", "pcm_s16le"]
        cmd += ["-filter_complex", fc, "-map", "[out]", *codec, a.out]
    subprocess.run(cmd, check=True)
    print(f"wrote {a.out}: {len(cues)} sfx cues, music={'yes' if a.music else 'no'}")
    if a.music:
        lvl = bed_level(a.voice, a.music, a.music_lufs, dur)
        hint = ("too quiet, raise --music-lufs" if lvl < -28 else "too loud, lower --music-lufs" if lvl > -23 else "ok")
        print(f"ducked music bed: {lvl:.1f} LUFS (aim -27..-24, voice is -14) -> {hint}")


if __name__ == "__main__":
    main()
