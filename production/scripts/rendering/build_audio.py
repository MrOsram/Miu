"""Audio production: narration (Piper fa_IR voice, actually executed), procedural ambience / SFX / restrained score.
Stems are kept separate: narration, music, sfx(+ambience). Outputs per sequence in audio/ + mixes for muxing."""
import sys, os, wave, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from story import SEQS, SHOT, AUDIO, MUSIC, timeline, FPS

SR = 44100
A = "/app/production/audio"
for d in ("narration", "music", "sound_effects", "mixes"):
    os.makedirs(f"{A}/{d}", exist_ok=True)


def R(s):
    return np.random.default_rng(int(s))


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, fc):
    return sosfilt(butter(2, fc, btype="low", fs=SR, output="sos"), x)


def hp(x, fc):
    return sosfilt(butter(2, fc, btype="high", fs=SR, output="sos"), x)


def tt(d):
    return np.arange(int(d * SR)) / SR


def norm(x, peak=1.0):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def stereo(f, d, seed):
    return np.stack([f(d, seed), f(d, seed + 101)])


def _wind(d, s):
    t = tt(d)
    x = band(R(s).standard_normal(len(t)), 140, 1100)
    lfo = np.clip(0.55 + 0.45 * np.sin(2 * np.pi * 0.11 * t + s) * np.sin(2 * np.pi * 0.037 * t + s * 0.3), 0.08, 1)
    return x / (x.std() + 1e-9) * 0.10 * lfo


def _fire(d, s):
    t, n = tt(d), int(d * SR)
    r = R(s)
    rum = band(r.standard_normal(n), 40, 280) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t + s))
    imp = np.zeros(n)
    k = int(d * 26)
    imp[r.integers(0, n, k)] = r.uniform(0.2, 1, k)
    ir = np.exp(-np.arange(int(.014 * SR)) / (.003 * SR)) * r.standard_normal(int(.014 * SR))
    crack = hp(fftconvolve(imp, ir)[:n], 1400)
    return rum / (rum.std() + 1e-9) * 0.09 + crack / (crack.std() + 1e-9) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.17 * t + s) ** 2)


def _water(d, s):
    t = tt(d)
    x = band(R(s).standard_normal(len(t)), 300, 2600)
    return x / (x.std() + 1e-9) * 0.05 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.42 * t + s))


def _rift(d, s):
    t = tt(d)
    x = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.35 * np.sin(2 * np.pi * 82.4 * t + 1) + 0.2 * np.sin(2 * np.pi * 110.5 * t)
    x = x * (0.7 + 0.3 * np.sin(2 * np.pi * 2.7 * t))
    sh = band(R(s).standard_normal(len(t)), 2500, 4200) * 0.03 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t))
    return (x * 0.17 + sh) * 0.85


def _drone(d, s):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * t + p) for a, f, p in ((.5, 36.7, 0), (.3, 55.0, 1), (.2, 73.5, 2), (.1, 110.2, 3)))
    return x * 0.2 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * t))


AMB = {"wind": _wind, "fire": _fire, "water": lambda d, s: _water(d, s) + _wind(d, s) * 0.4, "rift": _rift, "drone": _drone,
       "night": lambda d, s: _wind(d, s) * 0.6 + _fire(d, s) * 0.25}


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def sfx(name, seed=0):
    r = R(seed + hash(name) % 1000)
    if name == "step":
        n = int(.35 * SR)
        thump = np.sin(2 * np.pi * (60 - 20 * np.arange(n) / n) * np.arange(n) / SR) * env_exp(n, .07)
        click = lp(r.standard_normal(n), 900) * env_exp(n, .02)
        return thump * 0.6 + click * 0.5
    if name == "clang":
        n = int(2.2 * SR)
        t = np.arange(n) / SR
        x = sum(a * np.sin(2 * np.pi * 1180 * p * t) * np.exp(-t / d) for a, p, d in ((1, 1, .9), (.7, 2.76, .5), (.5, 5.4, .3), (.3, 8.93, .2)))
        x += hp(r.standard_normal(n), 2500) * env_exp(n, .03) * 1.5
        return x * 0.45
    if name == "splash":
        n = int(.7 * SR)
        return hp(r.standard_normal(n), 700) * env_exp(n, .12) * 0.5
    if name == "whoosh":
        n = int(.7 * SR)
        e = np.sin(np.pi * np.arange(n) / n) ** 1.8
        return band(r.standard_normal(n), 500, 5200) * e * 0.5
    if name == "boom":
        n = int(1.6 * SR)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (36 + 80 * np.exp(-t * 6)) * t) * np.exp(-t / .55) + lp(r.standard_normal(n), 250) * np.exp(-t / .25) * .6) * 0.8
    if name == "riser":
        n = int(3.2 * SR)
        t = np.arange(n) / SR
        e = (t / t[-1]) ** 2
        return (band(r.standard_normal(n), 300, 3800) * 0.4 + np.sin(2 * np.pi * (120 + 700 * (t / t[-1]) ** 2) * t) * 0.15) * e
    if name == "heart":
        n = int(.6 * SR)
        t = np.arange(n) / SR
        b = lambda t0: np.where(t >= t0, np.sin(2 * np.pi * 58 * (t - t0)) * np.exp(-(t - t0) / .09), 0)
        return (b(0) + 0.7 * b(.26)) * 0.9
    if name == "glitch":
        n = int(.5 * SR)
        x = np.zeros(n)
        for k in range(9):
            a, l = int(r.integers(0, n - 2000)), int(r.integers(300, 2200))
            seg = np.sign(r.standard_normal(l)) * r.uniform(.2, .7)
            x[a:a + l] += np.repeat(seg[::8], 8)[:l]
        return hp(x, 600) * 0.4
    if name == "beep":
        n = int(.09 * SR)
        t = np.arange(n) / SR
        return np.sign(np.sin(2 * np.pi * 1400 * t)) * np.sin(np.pi * t / t[-1]) * 0.18
    if name == "draw":
        n = int(.95 * SR)
        t = np.arange(n) / SR
        return (band(r.standard_normal(n), 2500, 9000) * (np.sin(np.pi * t / t[-1]) ** 1.5) * 0.5 + np.sin(2 * np.pi * 3300 * t) * np.exp(-t / .5) * .12)
    if name == "slash":
        w_ = sfx("whoosh", seed) * 1.2
        c_ = hp(sfx("clang", seed)[: len(w_)], 1500) * 0.25
        return w_ + c_
    if name == "thud":
        return sfx("boom", seed)[: int(.8 * SR)] * 0.6
    if name == "crackle":
        n = int(.5 * SR)
        return hp(r.standard_normal(n) * (r.random(n) > 0.995), 1500) * env_exp(n, .1) * 3
    if name == "drip":
        n = int(.5 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * (900 + 900 * np.exp(-t * 60)) * t) * np.exp(-t / .05) * 0.25
    raise KeyError(name)


def place(buf, x, t0, gain=1.0):
    i = int(t0 * SR)
    if x.ndim == 1:
        x = np.stack([x, x * 0.96])
    n = min(x.shape[1], buf.shape[1] - i)
    if n > 0 and i >= 0:
        buf[:, i:i + n] += x[:, :n] * gain


def pad(d, root, level, seed=0):
    t = tt(d)
    chords = [(1, 1.189, 1.498), (0.794, 1.0, 1.189), (0.891, 1.122, 1.335), (1, 1.189, 1.498)]
    out = np.zeros(len(t))
    seg = 9.0
    for k in range(int(d / seg) + 2):
        ch = chords[k % len(chords)]
        w = np.clip(np.sin(np.pi * np.clip((t - (k * seg - 2)) / (seg + 4), 0, 1)) ** 2, 0, 1)
        for j, m in enumerate(ch):
            f = root * 2 * m
            out += w * (np.sin(2 * np.pi * f * t + j) + 0.4 * np.sin(2 * np.pi * f * 1.003 * t) + 0.15 * np.sin(2 * np.pi * f * 2 * t)) * 0.05
        out += w * np.sin(2 * np.pi * root * m * 0.5 * t) * 0.05
    out *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t + seed)
    return np.stack([out, np.roll(out, 90)]) * level


def narration():
    p = f"{A}/narration/narration_fa.wav"
    if os.path.exists(p):
        return p
    sys.path.insert(0, "/home/user/.local/lib/python3.11/site-packages")
    from piper import PiperVoice
    raw = f"{A}/narration/_raw.wav"
    v = PiperVoice.load("/tmp/work/tts/fa_IR-amir-medium.onnx")
    with wave.open(raw, "wb") as w:
        v.synthesize_wav("همه‌چیز از اون شب شروع شد...", w)
    import imageio_ffmpeg
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", raw, "-filter:a", "atempo=0.84", "-ar", "44100", "-ac", "1", p], check=True)
    os.remove(raw)
    json.dump(dict(model="rhasspy/piper-voices fa_IR-amir-medium (medium, onnx)", engine="piper-tts 1.9.0 (executed)", text="همه‌چیز از اون شب شروع شد...",
                   post="atempo 0.84 + short reverb tail", license="voice model: see rhasspy/piper-voices model card (fa_IR amir)"),
              open(f"{A}/narration/narration_fa.json", "w"), ensure_ascii=False, indent=1)
    return p


def read_wav(p):
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x if w.getnchannels() == 1 else x[::w.getnchannels()]


def write_wav(p, x):
    x = np.clip(x, -1, 1)
    with wave.open(p, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x.T * 32767).astype(np.int16).tobytes())


def build():
    nar = read_wav(narration())
    ir = np.exp(-np.arange(int(1.1 * SR)) / (0.3 * SR)) * R(5).standard_normal(int(1.1 * SR)) * 0.04
    ir[0] = 1
    nar = fftconvolve(nar, ir)[: len(nar) + int(.8 * SR)]
    nar = norm(nar, 0.8)
    master = {"narration": [], "music": [], "sfx": []}
    for si, seq in enumerate(SEQS):
        tl, total = timeline(seq)
        n = int(round(total / FPS * SR))
        st = {k: np.zeros((2, n), np.float32) for k in master}
        for t in tl:
            sh = SHOT[t["id"]]
            amb, g, evs = AUDIO.get(t["id"], ("none", 0, []))
            t0 = t["start"] / FPS
            d = t["frames"] / FPS
            if amb != "none" and g > 0:
                x = np.stack([AMB[amb](d + 0.8, si * 7 + 3), AMB[amb](d + 0.8, si * 7 + 104)]) * g
                m = np.ones(x.shape[1])
                fi, fo = int(0.5 * SR), int(0.7 * SR)
                m[:fi] = np.linspace(0, 1, fi)
                m[-fo:] = np.linspace(1, 0, fo)
                place(st["sfx"], x * m, max(0, t0 - 0.1), 1.0)
            for (te, name, gg) in evs:
                place(st["sfx"], sfx(name, si), t0 + te, gg)
        root, lvl = MUSIC[seq["id"]]
        mus = pad(total / FPS, root, lvl * 0.5, si)
        L = mus.shape[1]
        st["music"][:, :min(n, L)] += mus[:, :n]
        if seq["id"] == "SEQ00":
            place(st["narration"], nar, 1.6, 1.0)
        # duck music + ambience under narration, apply sequence fades
        duck = np.ones(n)
        if seq["id"] == "SEQ00":
            a, b = int(1.4 * SR), int((1.6 + len(nar) / SR) * SR)
            duck[a:b] = 0.45
        env = np.ones(n)
        fi, fo = seq["fade_in"] / FPS * SR, seq["fade_out"] / FPS * SR
        if fi:
            env[: int(fi)] = np.linspace(0, 1, int(fi))
        if fo:
            env[-int(fo):] = np.linspace(1, 0, int(fo))
        for k in st:
            st[k] *= env
        st["music"] *= duck
        st["sfx"] *= np.where(duck < 1, 0.7, 1.0)
        for k in st:
            write_wav(f"{A}/{ {'narration': 'narration', 'music': 'music', 'sfx': 'sound_effects'}[k] }/{seq['id']}_{k}.wav", st[k])
            master[k].append(st[k])
        mix = np.tanh((st["narration"] * 1.0 + st["music"] * 1.0 + st["sfx"] * 1.0) * 1.1) * 0.92
        write_wav(f"{A}/mixes/{seq['id']}_mix.wav", mix)
        print(seq["id"], "audio", round(n / SR, 2), "s")
    for k, d in (("narration", "narration"), ("music", "music"), ("sfx", "sound_effects")):
        write_wav(f"{A}/{d}/MASTER_{k}.wav", np.concatenate(master[k], 1))
    mm = np.concatenate([np.tanh((a + b + c) * 1.1) * 0.92 for a, b, c in zip(master["narration"], master["music"], master["sfx"])], 1)
    write_wav(f"{A}/mixes/MASTER_mix.wav", mm)
    print("master audio", round(mm.shape[1] / SR, 2), "s")


if __name__ == "__main__":
    build()
