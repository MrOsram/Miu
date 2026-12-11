"""Sequence 00 + 01: cold open (torii) and 'The Rift & Awakening' (S01-S07)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *

RED = (35, 35, 255)


def band_mask(h, w, y0, y1, feather=0.08):
    ys = np.linspace(0, 1, h // 2, dtype=np.float32)
    prof = np.array([smooth(y0 - feather, y0, y) * (1 - smooth(y1, y1 + feather, y)) for y in ys], np.float32)
    return np.repeat(prof[:, None], w // 2, 1)


# ===================================================================== S00 / S35  walking past the torii
def torii(dur, opening=True):
    P = Plate.from_slug("walking-past-the-torii")
    leaves = Drift(30, 7, area=(0, 0, 1, 0.5), vx=(-35, 35), vy=(25, 70), life=(4, 8), size=(1.4, 3.0), wob=(10, 30))
    dust = Drift(70, 9, area=(0, 0.2, 1, 0.9), vx=(-8, 12), vy=(-4, 6), life=(3, 7), size=(0.8, 1.7))
    noise = Noise(270, 480, seed=3, cells=4)
    mask = band_mask(P.rect[3], P.rect[2], 0.55, 0.88)
    sub = persian_alpha("همه‌چیز از اون شب شروع شد...", 66, "Light")

    def rig(r, t):
        r.wave(r.blob(0.40, 0.78, 0.10, 0.14), ax=7, ay=1.5, ky=2.2, t=t, speed=0.8)
        r.wave(r.blob(0.40, 0.44, 0.07, 0.05), ax=6, ay=4, ky=4, t=t, speed=1.6)
        bob = abs(math.sin(math.pi * t / 0.95))
        r.shift(r.blob(0.47, 0.62, 0.10, 0.30), dx=1.2 * math.sin(2 * math.pi * t / 1.9), dy=-3.2 * bob)
        r.shift(r.blob(0.46, 0.88, 0.09, 0.07), dx=5 * math.sin(2 * math.pi * t / 1.9))
        water = r.poly([(0, 0.84), (1, 0.84), (1, 1), (0, 1)], blur=0.01)
        r.ripple(water, 2.2, t, k=60, speed=0.9)
        r.wave(r.blob(0.22, 0.12, 0.2, 0.12), ax=3, ay=2, ky=2, t=t, speed=0.6)  # maple branches

    def frame(ctx):
        v, t = ctx.view, ctx.t
        v = smoke_overlay(v, noise, t, mask, color=(155, 150, 168), alpha=0.17, speed=(12, -2))
        draw_leaves(v, leaves, t, scale=ctx.zoom)
        lay = np.zeros_like(v)
        draw_embers(lay, dust, t, color=(150, 160, 170), intensity=0.5, scale=ctx.zoom * 0.8)
        mx, my = ctx.map(0.62, 0.2)
        radial_glow(v, (mx, my), 260 * ctx.zoom, (70, 95, 115), 0.10 + 0.04 * math.sin(t * 1.3))
        v = add_glow(v, lay, 0.8, 6)
        if opening:
            a0 = 1.5
            sweep = clamp((t - a0) / 1.9)
            fade = 1 - smooth(5.0, 5.9, t)
            if sweep > 0 and fade > 0:
                a = sub.copy()
                xcut = a.shape[1] * (1 - sweep)
                cols = np.arange(a.shape[1], dtype=np.float32)
                a *= np.clip((cols - xcut) / 60.0, 0, 1)[None, :]
                overlay_alpha(v, a, ctx.w / 2, ctx.h * 0.87, opacity=fade * 0.96)
        return v

    cam = std_cam(dur, (0.47, 0.55, 1.0), (0.53, 0.46, 1.2), 0.7) if opening else \
        std_cam(dur, (0.53, 0.46, 1.2), (0.49, 0.53, 1.0), 0.5)
    return Shot(None, dur, cam, rig, None, frame, lambda t: dict(gain=(1.0, 1.0, 1.02), bloom=0.22, bloom_thr=205, vig=0.38, grain=3), plate=P)


# ===================================================================== S01 reaching through the rift
def reaching(dur):
    P = Plate.from_slug("01-reaching-through-the-rift")
    sw = Swirl(P.w, P.h, (0.875, 0.42), 0.34)
    emb = Drift(110, 11, area=(0, 0.1, 1, 1), vx=(10, 60), vy=(-70, -15), life=(2.5, 5), size=(1, 2.6))
    rocks = Drift(14, 5, area=(0.3, 0.1, 1, 0.9), vx=(15, 50), vy=(-20, 10), life=(5, 9), size=(3, 7))
    pn = lambda t: clamp(t / dur)

    def plate_fn(img, t, f):
        return sw.apply(img, t, deg_per_s=6.5, pulse=0.04, hz=0.33)

    def rig(r, t):
        r.wave(r.blob(0.26, 0.50, 0.14, 0.30), ax=4, ay=3, ky=2.4, t=t, speed=0.9)         # coat / hair of the near figure
        r.shift(r.blob(0.60, 0.52, 0.05, 0.05), dx=9 * EASE["io"](pn(t)), dy=-3 * EASE["io"](pn(t)))  # reaching hand
        far = r.blob(0.70, 0.57, 0.05, 0.10)
        r.shift(far, dx=-6 * math.sin(2 * math.pi * t / 2.4) - 10 * EASE["io"](pn(t)), dy=2 * math.sin(2 * math.pi * t / 3.1))  # far figure strained toward rift
        r.wave(r.blob(0.70, 0.52, 0.05, 0.05), ax=4, ay=3, ky=5, t=t, speed=1.8)             # far figure's hair

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(30, 50, 255), intensity=0.9, scale=ctx.zoom)
        cx, cy = ctx.map(0.875, 0.42)
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 0.33 * t)
        radial_glow(v, (cx, cy), 620 * ctx.zoom, (0, 10, 120), 0.35 + 0.25 * pulse)
        v = add_glow(v, lay, 0.9, 8)
        draw_specks(v, rocks, t, color=(8, 6, 10), alpha=0.9, scale=ctx.zoom * 1.6)
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0), (0.64, 0.50, 1.16, -0.8), 1.2),
                rig, plate_fn, frame, lambda t: dict(gain=(1, 1, 1.06), bloom=0.38, bloom_thr=140, vig=0.45, grain=3.5), plate=P)


# ===================================================================== S02 pulled into the void
def pulled(dur):
    P = Plate.from_slug("03-pulled-into-the-void")
    sw = Swirl(P.w, P.h, (0.78, 0.46), 0.36)
    emb = Drift(130, 21, area=(0, 0, 1, 1), vx=(20, 80), vy=(-50, 20), life=(2, 4.5), size=(1, 2.8))
    rocks = Drift(18, 8, area=(0.2, 0.05, 1, 0.95), vx=(30, 90), vy=(-20, 15), life=(4, 8), size=(4, 11))
    pn = lambda t: EASE["io"](clamp(t / dur))

    def plate_fn(img, t, f):
        return sw.apply(img, t, deg_per_s=8, pulse=0.045, hz=0.4)

    def rig(r, t):
        r.wave(r.blob(0.33, 0.40, 0.20, 0.20), ax=7, ay=5, ky=2.6, t=t, speed=1.1)      # long hair streaming toward rift
        g = r.blob(0.52, 0.42, 0.10, 0.20)                                              # girl pulled toward the opening
        r.shift(g, dx=16 * pn(t), dy=-6 * pn(t))
        r.scale(g, (0.52, 0.42), 1 - 0.035 * pn(t))
        hand = r.blob(0.62, 0.78, 0.14, 0.14)                                           # foreground hand reaches to camera
        r.scale(hand, (0.55, 0.82), 1 + 0.07 * pn(t))
        r.wave(r.blob(0.66, 0.40, 0.04, 0.05), ax=3, ay=3, ky=5, t=t, speed=2.0)         # far hand fingers

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(25, 45, 255), intensity=0.9, scale=ctx.zoom)
        cx, cy = ctx.map(0.78, 0.46)
        radial_glow(v, (cx, cy), 700 * ctx.zoom, (0, 8, 130), 0.3 + 0.2 * (0.5 + 0.5 * math.sin(2 * math.pi * 0.4 * t)))
        v = add_glow(v, lay, 0.9, 8)
        draw_specks(v, rocks, t, color=(10, 8, 14), alpha=0.92, scale=ctx.zoom * 1.4)
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0, 1.2), (0.58, 0.50, 1.14, -1.4), 1.3),
                rig, plate_fn, frame, lambda t: dict(gain=(1, 1, 1.05), bloom=0.4, bloom_thr=140, vig=0.4, grain=3.5), plate=P)


# ===================================================================== S03 system awakening
def awakening(dur):
    P = Plate.from_slug("02-system-awakening")
    pw, ph = P.w, P.h
    eye = (0.59, 0.37)
    veins = Veins(eye, seed=4, n=16, length=0.30)
    noise = Noise(120, 214, seed=2)
    lab = (int(0.535 * pw), int(0.345 * ph), int(0.655 * pw), int(0.40 * ph))

    def plate_fn(img, t, f):
        out = img.copy()
        y0, y1, x0, x1 = int(.33 * ph), int(.42 * ph), int(.40 * pw), int(.95 * pw)
        rng = np.random.default_rng(100 + int(t * 12))
        amp = int(10 + 36 * smooth(0, 4, t))
        yy = y0
        while yy < y1:
            hh = int(rng.integers(4, 14))
            if rng.random() < 0.55:
                sh = int(rng.integers(-amp, amp + 1))
                out[yy:yy + hh, x0:x1] = np.roll(img[yy:yy + hh, x0:x1], sh, axis=1)
            yy += hh
        out[lab[1]:lab[3], lab[0]:lab[2]] = img[lab[1]:lab[3], lab[0]:lab[2]]  # 'System' label is never distorted
        return out

    def rig(r, t):
        r.scale(r.blob(0.5, 0.9, 0.30, 0.25), (0.5, 0.95), 1 + 0.007 * math.sin(2 * math.pi * t / 2.2))  # breathing
        r.shift(r.blob(0.50, 0.66, 0.07, 0.05), dy=2.6 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 1.3)))  # jaw: fast scared breath
        r.wave(r.blob(0.5, 0.12, 0.30, 0.14), ax=3, ay=2, ky=3, t=t, speed=1.1)
        r.shift(r.blob(0.43, 0.37, 0.025, 0.035), dx=1.6 * math.sin(2 * math.pi * t * 3.1), dy=1.0 * math.sin(2 * math.pi * t * 2.3))  # pupil tremor

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        g = smooth(0.6, 4.8, t)
        pulse = 0.75 + 0.25 * math.sin(2 * math.pi * 1.3 * t)
        veins.draw(lay, ctx, g, color=(25, 25, 255), width=2.2, pulse=pulse)
        ex, ey = ctx.map(*eye)
        radial_glow(v, (ex, ey), 340 * ctx.zoom, (0, 5, 150), (0.25 + 0.5 * g) * pulse)
        v = add_glow(v, lay, 1.0, 10)
        tear(v, ctx, [(0.345, 0.33), (0.352, 0.42), (0.356, 0.52)], t, 2.0, 2.4, size=0.8, grow=0.4)  # sweat bead
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0), (0.54, 0.43, 1.2), 0.9),
                rig, plate_fn, frame, lambda t: dict(gain=(1, 1, 1.05), bloom=0.35, bloom_thr=150, vig=0.35, grain=3), plate=P)


# ===================================================================== cards (system graphics are original pixels, revealed/glitched in a controlled way)
def card_shot(slug, dur, xr, yr, reveal, glitches, cam, bands=None, base=0.10, extra=None, post=None):
    P = Plate.from_slug(slug)
    pw, ph = P.w, P.h
    if bands is None:
        bands = find_bands(P.img, xr=xr, yr=yr)
    else:
        bands = [(int(a * pw), int(b * ph), int(c * pw), int(d * ph)) for a, b, c, d in bands]
    print(f"[{slug}] text bands (px):", bands)

    def frame(ctx):
        v, t, f = ctx.view, ctx.t, ctx.f
        rects = []
        for (x0, y0, x1, y1) in bands:
            a, b = ctx.map(x0 / pw, y0 / ph), ctx.map(x1 / pw, y1 / ph)
            rects.append((max(0, int(a[0])), max(0, int(a[1])), min(ctx.w, int(b[0])), min(ctx.h, int(b[1]))))
        amt = base + sum(a for (t0, t1, a) in glitches if t0 <= t < t1)
        prot = [r for r, (ts, tl) in zip(rects, reveal) if t > ts + tl + 0.2]
        if amt > 0.05:
            v = glitch(v, f, min(1.3, amt), seed=7, protect=prot, bands=10)
        for r, (ts, tl) in zip(rects, reveal):
            p = clamp((t - ts) / tl)
            x0, y0, x1, y1 = r
            if p <= 0:
                v[y0:y1, x0:x1] = 0
            elif p < 1:
                n = 24
                xc = int(x0 + (x1 - x0) * int(p * n) / n)
                v[y0:y1, xc:x1] = 0
                v[y0:y1, xc:min(ctx.w, xc + 9)] = (45, 45, 255)
            else:
                pulse = 0.18 * (0.5 + 0.5 * math.sin(2 * math.pi * 1.1 * t))
                roi = v[y0:y1, x0:x1]
                v[y0:y1, x0:x1] = cv2.add(roi, cv2.convertScaleAbs(roi, alpha=pulse))
        if extra:
            v = extra(ctx, v, rects)
        return v

    return Shot(None, dur, cam, None, None, frame, post or (lambda t: dict(gain=(1, 1, 1.04), bloom=0.45, bloom_thr=120, vig=0.45, grain=4)), plate=P)


def card_init(dur):
    return card_shot("frame-031", dur, (0.25, 0.9), (0.05, 0.95),
                     bands=[(0.45, 0.16, 0.56, 0.40), (0.28, 0.47, 0.88, 0.60), (0.24, 0.655, 0.77, 0.74)],
                     reveal=[(0.5, 0.35), (0.95, 1.1), (2.0, 1.2)],
                     glitches=[(0, 0.55, 1.0), (1.9, 2.05, 0.7), (3.1, 3.2, 0.5)],
                     cam=std_cam(dur, (0.5, 0.5, 1.0), (0.5, 0.5, 1.05), 0.4))


def card_alert(dur):
    return card_shot("frame-032", dur, (0.50, 0.93), (0.10, 0.92),
                     bands=[(0.505, 0.235, 0.90, 0.375), (0.505, 0.495, 0.90, 0.58), (0.505, 0.63, 0.90, 0.735)],
                     reveal=[(0.6, 0.5), (1.5, 1.3), (2.7, 1.0)],
                     glitches=[(0, 0.4, 0.8), (2.6, 2.7, 0.5)],
                     cam=std_cam(dur, (0.5, 0.5, 1.0), (0.56, 0.5, 1.07), 0.4))


# ===================================================================== S05 red eye awakened
def red_eye(dur):
    P = Plate.from_slug("frame-012")
    eye = (0.54, 0.33)
    veins = Veins(eye, seed=9, n=12, length=0.2)
    veins.lines = [(p, d, w) for p, d, w in veins.lines]
    leaves = Drift(14, 4, area=(0, 0, 1, 1), vx=(-40, 10), vy=(10, 40), life=(4, 8), size=(1.5, 3.5), wob=(6, 20))
    noise = Noise(140, 250, seed=5)

    def rig(r, t):
        sky = r.lum_weight(P.img, 0.22, 0.42)
        r.haze(sky, noise, 3.2, t, speed=(5, -3))
        r.wave(r.blob(0.50, 0.12, 0.22, 0.14), ax=2.6, ay=1.6, ky=3, t=t, speed=0.9)
        r.scale(r.blob(0.5, 0.97, 0.35, 0.12), (0.5, 1.0), 1 + 0.006 * math.sin(2 * math.pi * t / 2.6))
        r.shift(r.blob(0.43, 0.64, 0.05, 0.04), dy=1.6 * math.sin(2 * math.pi * t / 1.7))  # mouth trembles

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        ex, ey = ctx.map(*eye)
        ig = smooth(0.0, 1.0, t)
        pulse = 0.8 + 0.2 * math.sin(2 * math.pi * 1.6 * t)
        veins.draw(lay, ctx, smooth(0.8, 4.2, t), color=(25, 25, 255), width=1.8, pulse=pulse)
        radial_glow(v, (ex, ey), 120 * ctx.zoom, (0, 0, 230), 0.9 * ig * pulse)
        radial_glow(v, (ex - 40 * ctx.zoom, ey + 50 * ctx.zoom), 300 * ctx.zoom, (0, 0, 80), 0.6 * ig * pulse)  # red light spill on cheek
        v = add_glow(v, lay, 1.0, 9)
        draw_leaves(v, leaves, t, palette=((40, 38, 45), (30, 28, 36)), scale=ctx.zoom * 0.9, kind="petal", alpha=0.9)
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0), (0.53, 0.42, 1.24), 0.8), rig, None, frame,
                lambda t: dict(gain=(1, 1, 1.03), bloom=0.3, bloom_thr=170, vig=0.4, grain=3.5), plate=P)


# ===================================================================== S07 the red-eyed entity (restrained, deliberate)
def entity(dur):
    P = Plate.from_slug("04-the-red-eyed-entity")
    noise = Noise(140, 250, seed=8)
    shade = Noise(135, 240, seed=12, cells=3, octaves=3)
    emb = Drift(60, 31, area=(0, 0.3, 1, 1), vx=(-8, 8), vy=(-30, -8), life=(4, 8), size=(0.8, 1.8))
    e1, e2 = (0.497, 0.17), (0.607, 0.14)

    def rig(r, t):
        face = r.blob(0.53, 0.28, 0.18, 0.28)
        r.rotate(face, (0.53, 0.72), 0.55 * math.sin(2 * math.pi * t / 4.0))
        r.shift(face, dx=2.2 * math.sin(2 * math.pi * t / 5.3), dy=1.2 * math.sin(2 * math.pi * t / 3.7))
        r.shift(r.blob(*e1, 0.016, 0.026), dx=2.4 * math.sin(2 * math.pi * t / 2.9 + 0.3), dy=1.4 * math.sin(2 * math.pi * t / 3.4))  # eyes drift independently
        r.shift(r.blob(*e2, 0.016, 0.026), dx=2.4 * math.sin(2 * math.pi * t / 3.3 + 2.0), dy=1.4 * math.sin(2 * math.pi * t / 2.6 + 1.0))
        r.wave(r.blob(0.30, 0.30, 0.10, 0.30), ax=3.5, ay=2, ky=3, t=t, speed=0.45)       # hair
        r.wave(r.blob(0.68, 0.30, 0.08, 0.30), ax=3.5, ay=2, ky=3, t=t, speed=0.5, phase=1.2)
        r.wave(r.blob(0.15, 0.72, 0.18, 0.18), ax=5, ay=3, ky=2, t=t, speed=0.4)          # dark appendages
        r.wave(r.blob(0.86, 0.66, 0.12, 0.18), ax=4, ay=3, ky=2, t=t, speed=0.4, phase=2)
        r.scale(r.blob(0.5, 0.88, 0.30, 0.14), (0.5, 0.95), 1 + 0.006 * math.sin(2 * math.pi * t / 3.2))  # breathing
        r.shift(r.blob(0.56, 0.35, 0.10, 0.05), dy=1.5 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 3.2)))  # jaw
        r.haze(r.lum_weight(P.img, 0.10, 0.30) * (1 - r.blob(0.53, 0.35, 0.2, 0.35)), noise, 2.4, t, speed=(4, -6))

    def frame(ctx):
        v, t = ctx.view, ctx.t
        v = smoke_overlay(v, shade, t, None, color=(0, 0, 4), alpha=0.42, speed=(3, 1.5), thr=0.5, soft=0.35)
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(25, 60, 255), intensity=0.7, scale=ctx.zoom)
        for (u, w_), ph in ((e1, 0.0), (e2, 1.3)):
            x, y = ctx.map(u, w_)
            radial_glow(v, (x, y), 50 * ctx.zoom, (0, 0, 150), 0.5 + 0.3 * math.sin(2 * math.pi * 0.7 * t + ph))
        return add_glow(v, lay, 0.8, 6)

    return Shot(None, dur, std_cam(dur, (0.5, 0.45, 1.0), (0.54, 0.30, 1.16), 0.5), rig, None, frame,
                lambda t: dict(gain=(1, 1, 1.04), bloom=0.3, bloom_thr=150, vig=0.5, grain=3.2), plate=P)


BUILDERS = {
    "S00": lambda d: torii(d, True),
    "S01": reaching, "S02": pulled, "S03": awakening,
    "S04": card_init, "S05": red_eye, "S06": card_alert, "S07": entity,
}
