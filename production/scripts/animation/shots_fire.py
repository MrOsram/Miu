"""Sequence 02 (S08-S11) 'Fire & Pursuit' + S18 companions."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *
from shots_rift import band_mask, RED


def _fw(img, exclude=(), region=None, minv=120, sat=105):
    m = fire_mask(img, exclude, minv, sat)
    if region:
        h, w = m.shape
        z = np.zeros_like(m)
        z[int(region[1] * h):int(region[3] * h), int(region[0] * w):int(region[2] * w)] = 1
        m *= z
    return m


# ------------------------------------------------------------------ shared builder: the two companions before the burning city
def pair_shot(slug, dur, moon, cam, head_turn=False, seed=3):
    P = Plate.from_slug(slug)
    fw = _fw(P.img, exclude=[(moon[0], moon[1], 0.075)])
    fw_small = cv2.resize(fw, (P.w // 4, P.h // 4))
    anchors = sample_points(cv2.resize(fw, (480, 270)), 14, seed, 0.7)
    noise = Noise(270, 480, seed=seed, cells=5)
    sky = Noise(120, 214, seed=seed + 1)
    emb = Drift(150, seed + 4, area=(0, 0.3, 1, 1), vx=(-50, 40), vy=(-140, -40), life=(1.8, 4.0), size=(1, 2.8))
    ash = Drift(40, seed + 5, area=(0, 0, 1, 0.8), vx=(-40, 10), vy=(10, 40), life=(3, 6), size=(1.2, 2.4))

    def rig(r, t):
        r.haze(fw_small, noise, 3.4, t, speed=(10, -34))                                       # flames lick upward
        r.haze(r.blob(0.5, 0.12, 0.6, 0.14), sky, 3.0, t, speed=(5, -2))                      # smoke ceiling drifts
        r.wave(r.blob(0.17, 0.60, 0.13, 0.12), ax=9, ay=4, ky=2.4, t=t, speed=1.0)             # girl's hair streams in the wind
        r.wave(r.blob(0.62, 0.33, 0.07, 0.07), ax=2.6, ay=2.2, ky=4, t=t, speed=1.5)          # boy's hair
        r.wave(r.blob(0.55, 0.90, 0.22, 0.10), ax=5, ay=2.5, ky=2.2, t=t, speed=0.9)          # cloaks
        r.wave(r.blob(0.14, 0.27, 0.035, 0.08), ax=5, ay=3, ky=3, t=t, speed=1.7)             # torn banner on the torii
        r.scale(r.blob(0.60, 0.65, 0.13, 0.15), (0.6, 0.7), 1 + 0.006 * math.sin(2 * math.pi * t / 2.3))
        r.scale(r.blob(0.33, 0.72, 0.10, 0.13), (0.33, 0.78), 1 + 0.006 * math.sin(2 * math.pi * t / 2.0 + 0.8))
        r.shift(r.blob(0.63, 0.44, 0.03, 0.03), dy=1.8 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 1.4)))  # boy's mouth, shaking breath
        if head_turn:
            r.rotate(r.blob(0.62, 0.34, 0.07, 0.09), (0.62, 0.45), -1.6 * smooth(1.5, 4.5, t))  # boy lowers his gaze toward her

    def plate_fn(img, t, f):
        return fire_glow_plate(img, fw, noise, t, amp=55, speed=(8, -32))

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        draw_flames = flame_tongues(lay, ctx, anchors, t, strength=0.6)
        draw_embers(lay, emb, t, color=(25, 130, 255), intensity=1.0, scale=ctx.zoom)
        mx, my = ctx.map(*moon)
        radial_glow(v, (mx, my), 240 * ctx.zoom, (10, 20, 140), 0.25 + 0.1 * math.sin(t * 1.1))
        v = add_glow(v, lay, 0.75, 8)
        draw_specks(v, ash, t, color=(14, 12, 16), alpha=0.7, scale=ctx.zoom)
        return v

    return Shot(None, dur, cam, rig, plate_fn, frame,
                lambda t: dict(gain=(1, 1.0, 1.04), bloom=0.32, bloom_thr=165, vig=0.42, grain=3.4,
                               exposure=1 + 0.035 * math.sin(t * 9.1) + 0.02 * math.sin(t * 23.0)), plate=P)


def burning_castle(dur):
    return pair_shot("05-burning-castle", dur, (0.40, 0.11), std_cam(dur, (0.5, 0.5, 1.0), (0.52, 0.52, 1.13), 0.9), seed=3)


def companions(dur):
    return pair_shot("13-burning-city-companions", dur, (0.13, 0.17), std_cam(dur, (0.46, 0.55, 1.12), (0.5, 0.5, 1.0), 0.7), head_turn=True, seed=8)


# ------------------------------------------------------------------ S09 frame-013: the rescue key-pose, animated as an action beat
def rescue(dur):
    P = Plate.from_slug("frame-013")
    noise = Noise(120, 200, seed=6)
    emb = Drift(45, 12, area=(0.45, 0.35, 1, 0.95), vx=(-10, 30), vy=(-50, -15), life=(2, 4), size=(1, 2.2))

    def act(t):  # anticipation (lean back) -> explosive reach -> settle
        return -smooth(0.0, 0.5, t) + 2.0 * smooth(0.5, 0.95, t) - 0.35 * smooth(1.3, 2.6, t)

    def rig(r, t):
        u = act(t)
        fig = r.blob(0.45, 0.55, 0.34, 0.42)
        r.shift(fig, dx=13 * u, dy=-4 * max(0, u))
        r.scale(r.blob(0.78, 0.40, 0.17, 0.13), (0.55, 0.5), 1 + 0.055 * smooth(0.5, 1.1, t))          # arm extends from the shoulder
        r.rotate(r.blob(0.80, 0.42, 0.14, 0.14), (0.58, 0.5), -2.5 * smooth(0.5, 1.2, t))
        r.wave(r.blob(0.42, 0.20, 0.13, 0.10), ax=4.5, ay=3.2, ky=3, t=t, speed=2.6)                  # hair whips
        r.shift(r.blob(0.47, 0.46, 0.03, 0.04), dy=2.6 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.4 * t)))  # shouting jaw
        r.wave(r.blob(0.22, 0.68, 0.22, 0.22), ax=6, ay=4, ky=2.4, t=t, speed=1.6)                   # cloak flaps
        r.haze(r.lum_weight(P.img, 0.35, 0.6), noise, 3.5, t, speed=(5, -3))

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(25, 110, 255), intensity=0.8, scale=ctx.zoom)
        cx, cy = ctx.map(0.5, 0.52)
        speed_lines(lay, (cx, cy), t, 0.5, 0.42, n=26, r_in=0.22, color=(150, 150, 158))
        return add_glow(v, lay, 0.7, 5)

    cam = Camera([(0, 0.50, 0.52, 1.0, 0, "io"), (0.5, 0.49, 0.52, 0.98, 0.3, "out"), (1.1, 0.56, 0.50, 1.14, -0.5, "io"), (dur, 0.60, 0.49, 1.2, -0.6)],
                 shake=[(0.5, 0.5, 6, 14)], hand=1.0, seed=2)
    return Shot(None, dur, cam, rig, None, frame, lambda t: dict(gain=(1, 1, 1.02), bloom=0.22, bloom_thr=190, vig=0.35, grain=3.5), plate=P)


# ------------------------------------------------------------------ S10 hidden in shadows
def shadows(dur):
    P = Plate.from_slug("08-hidden-in-the-shadows")
    leaves = Drift(16, 5, area=(0, 0, 1, 0.9), vx=(-60, 40), vy=(30, 90), life=(3, 6), size=(2.2, 4.2), wob=(10, 36))
    big = Drift(6, 15, area=(0, 0, 1, 0.9), vx=(-90, 60), vy=(50, 130), life=(3, 5), size=(5, 9), wob=(15, 40))
    eye_poly = [(0.40, 0.58), (0.45, 0.46), (0.54, 0.41), (0.63, 0.41), (0.71, 0.46), (0.77, 0.52), (0.73, 0.61), (0.60, 0.62), (0.48, 0.61)]
    pw, ph = P.w, P.h
    pm = np.zeros((ph, pw), np.uint8)
    cv2.fillPoly(pm, [np.array([[x * pw, y * ph] for x, y in eye_poly], np.int32)], 255)
    pm = cv2.GaussianBlur(pm, (0, 0), 5).astype(np.float32) / 255
    yy = np.arange(ph, dtype=np.float32)[:, None] / ph
    noise = Noise(100, 180, seed=2)

    def plate_fn(img, t, f):
        c = blink_curve(t, [2.1, 4.3], 0.30) * 0.78
        if c < 0.02:
            return img
        cut = 0.41 + c * 0.21
        lid = pm * np.clip((cut - yy) / 0.012, 0, 1)
        return blend_mask(img, np.full_like(img, (5, 4, 8)), lid)

    def rig(r, t):
        pn = clamp(t / dur)
        r.shift(r.blob(0.545, 0.49, 0.022, 0.05), dx=4.5 * math.sin(2 * math.pi * t / 3.6) + 2 * pn, dy=1.5 * math.sin(2 * math.pi * t / 2.7))  # slit pupil tracks
        gold = r.lum_weight(P.img, 0.45, 0.7) * r.blob(0.58, 0.52, 0.22, 0.14)
        r.shift(gold, dx=-9 * EASE["io"](pn))                                                          # reflected temple slides across the iris
        r.haze(gold, noise, 2.2, t, speed=(4, -2))
        r.wave(r.blob(0.86, 0.60, 0.12, 0.25), ax=3.5, ay=2.5, ky=3, t=t, speed=0.8)                  # blade-like hair tips
        r.wave(r.blob(0.50, 0.15, 0.25, 0.12), ax=2.5, ay=1.5, ky=2, t=t, speed=0.6)

    def frame(ctx):
        v, t = ctx.view, ctx.t
        draw_leaves(v, leaves, t, scale=ctx.zoom)
        draw_leaves(v, big, t, scale=ctx.zoom * 1.9, palette=((20, 20, 150), (25, 28, 175)))
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0), (0.56, 0.49, 1.22), 0.6), rig, plate_fn, frame,
                lambda t: dict(gain=(1, 1, 1.02), bloom=0.25, bloom_thr=185, vig=0.38, grain=3), plate=P)


# ------------------------------------------------------------------ S11 bridge to the moon
def bridge(dur):
    P = Plate.from_slug("07-bridge-to-the-moon")
    mask = band_mask(P.rect[3], P.rect[2], 0.36, 0.86)
    noise = Noise(270, 480, seed=14, cells=4)
    hz = Noise(120, 200, seed=15)
    leaves = Drift(26, 16, area=(0, 0, 1, 0.7), vx=(-30, 45), vy=(25, 70), life=(4, 8), size=(1.5, 3.2), wob=(10, 30))
    dust = Drift(60, 19, area=(0, 0.2, 1, 0.9), vx=(5, 20), vy=(-6, 2), life=(4, 8), size=(0.8, 1.6))

    def rig(r, t):
        step = abs(math.sin(math.pi * t / 0.8))
        r.shift(r.blob(0.325, 0.60, 0.05, 0.16), dx=1.0 * math.sin(2 * math.pi * t / 1.6), dy=-3.0 * step)       # walking bob
        r.shift(r.blob(0.325, 0.74, 0.04, 0.06), dx=4.0 * math.sin(2 * math.pi * t / 1.6))                      # stride
        r.wave(r.blob(0.30, 0.53, 0.04, 0.04), ax=5, ay=3, ky=4, t=t, speed=1.8)                               # scarf
        r.wave(r.blob(0.30, 0.66, 0.05, 0.08), ax=3.5, ay=1.5, ky=2.5, t=t, speed=1.1)                         # cloak hem
        r.haze(r.lum_weight(P.img, 0.35, 0.65) * r.blob(0.5, 0.55, 0.6, 0.35), hz, 2.6, t, speed=(5, -2))
        r.wave(r.blob(0.10, 0.10, 0.12, 0.08), ax=3, ay=2, ky=2, t=t, speed=0.7)                               # maple branch

    def frame(ctx):
        v, t = ctx.view, ctx.t
        v = smoke_overlay(v, noise, t, mask, color=(130, 175, 205), alpha=0.2, speed=(16, -2), thr=0.4)
        mx, my = ctx.map(0.76, 0.2)
        radial_glow(v, (mx, my), 300 * ctx.zoom, (60, 110, 150), 0.14 + 0.05 * math.sin(t * 1.2))
        draw_leaves(v, leaves, t, scale=ctx.zoom)
        lay = np.zeros_like(v)
        draw_embers(lay, dust, t, color=(110, 160, 190), intensity=0.55, scale=ctx.zoom * 0.8)
        return add_glow(v, lay, 0.8, 6)

    return Shot(None, dur, std_cam(dur, (0.40, 0.60, 1.0), (0.52, 0.46, 1.24), 0.7), rig, None, frame,
                lambda t: dict(gain=(1, 1.0, 1.01), bloom=0.3, bloom_thr=185, vig=0.38, grain=3), plate=P)


BUILDERS = {"S08": burning_castle, "S09": rescue, "S10": shadows, "S11": bridge, "S18": companions}
