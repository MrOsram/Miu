"""Sequence 06 — The Hunter under the Moon (S29-S34 action, S35 echo of the opening, S36 aftermath).

Key drawings are connected with optical-flow in-betweens (action-continuity), the painted blade
trails are removed and re-revealed along the real sweep of the sword (tip-following), and every
impact has anticipation -> contact flash -> hit-stop feel -> follow-through (sparks, water, petals)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *
from shots_rift import torii, band_mask
from shots_emotion import scene

SILV = (200, 180, 172)
PET = ((25, 25, 150), (30, 30, 185), (20, 20, 120))


def water_rig(r, t, y0=0.76, amp=2.6):
    water = r.poly([(0, y0), (1, y0), (1, 1), (0, 1)], blur=0.01)
    r.ripple(water, amp, t, k=55, speed=1.0)


def banners(r, t, pts, amp=5):
    for u, v in pts:
        r.wave(r.blob(u, v, 0.03, 0.08), ax=amp, ay=2.5, ky=3, t=t, speed=1.9, phase=u * 11)


# ------------------------------------------------------------------ S29 hunter walking toward the patrol
def hunter(dur):
    def rig(r, t):
        r.wave(r.blob(0.15, 0.66, 0.18, 0.25), ax=9, ay=3, ky=2.2, t=t, speed=1.0)             # tattered cloak
        r.wave(r.blob(0.30, 0.18, 0.08, 0.06), ax=5, ay=3, ky=3, t=t, speed=1.6)               # hat ribbons
        step = abs(math.sin(math.pi * t / 0.95))
        r.shift(r.blob(0.28, 0.55, 0.25, 0.45), dx=2 * math.sin(2 * math.pi * t / 1.9), dy=-2.8 * step)  # walking weight shift
        r.scale(r.blob(0.30, 0.45, 0.10, 0.15), (0.3, 0.7), 1 + 0.004 * math.sin(2 * math.pi * t / 2.4))
        banners(r, t, [(0.74, 0.37), (0.855, 0.36), (0.95, 0.34), (0.60, 0.38)], 5)
        r.wave(r.blob(0.78, 0.62, 0.20, 0.18), ax=0.9, ay=0.5, ky=2, t=t, speed=0.6)           # patrol idles
        water_rig(r, t, 0.78)
    return scene("hunter-walking-toward-patrol", dur, std_cam(dur, (0.38, 0.55, 1.0), (0.50, 0.50, 1.14), 0.7), rig,
                 mist=(0.55, 0.88, SILV, 0.2), leaves=(22, PET), moon=(0.64, 0.11, 300, (150, 140, 130), 0.10), seed=3)


# ------------------------------------------------------------------ S30 first lunge (in-between burst from S29, then the strike)
def lunge(dur):
    A = Plate.from_slug("hunter-walking-toward-patrol").img
    P = Plate.from_slug("first-lunge")
    fm = FlowMorph(cv2.resize(A, (P.w, P.h)), P.img)
    TM = 0.42

    def plate_fn(img, t, f):
        return fm.at(EASE["io"](clamp(t / TM))) if t < TM else img

    def rig(r, t):
        a = smooth(TM, TM + 0.5, t)
        r.wave(r.blob(0.20, 0.55, 0.20, 0.25), ax=8 + 8 * a, ay=3, ky=2.0, t=t, speed=1.6)
        r.wave(r.blob(0.37, 0.25, 0.10, 0.10), ax=5, ay=3, ky=3, t=t, speed=2.0)
        banners(r, t, [(0.74, 0.37), (0.855, 0.36), (0.95, 0.34)], 6)
        water_rig(r, t, 0.78, 3)

    def extra(ctx, v):
        lay = np.zeros_like(v)
        t = ctx.t
        foot = ctx.map(0.43, 0.90)
        droplets(lay, foot, t, TM, n=46, scale=ctx.zoom, seed=3)
        droplets(lay, ctx.map(0.30, 0.93), t, TM + 0.06, n=26, scale=ctx.zoom, seed=4)
        speed_lines(lay, ctx.map(0.46, 0.55), t, TM, 0.4, n=30, r_in=0.2, color=(215, 220, 235))
        ripples(lay, ctx.map(0.43, 0.93), t, TM, n=3, dur=1.8, rmax=(240 * ctx.zoom, 50 * ctx.zoom))
        return add_glow(v, lay, 0.8, 6)

    cam = Camera([(0, 0.46, 0.52, 1.0, 0, "in"), (TM, 0.48, 0.52, 1.03, 0, "out"), (dur, 0.52, 0.5, 1.12, 0)], shake=[(TM, 0.5, 9, 14)], hand=0.6, seed=6)
    s = scene("first-lunge", dur, cam, rig, mist=(0.6, 0.9, SILV, 0.16), leaves=(18, PET), moon=(0.53, 0.16, 300, (150, 140, 130), 0.10),
              extra=extra, plate_fn=plate_fn, seed=5)
    return s


# ------------------------------------------------------------------ S31 low-stance blade arc: trail follows the sweeping sword
def low_arc(dur):
    A = Plate.from_slug("first-lunge").img
    P = Plate.from_slug("low-stance-blade-arc")
    fm = FlowMorph(cv2.resize(A, (P.w, P.h)), P.img)
    tr = Trail(P.img, mode="x", thr=172, min_area=900, region=(0.30, 0.15, 1.0, 0.80), grow=4)
    TM, T0, T1 = 0.36, 0.55, 0.95

    def plate_fn(img, t, f):
        if t < TM:
            return fm.at(EASE["io"](clamp(t / TM)))
        head = 1.05 * clamp((t - T0) / (T1 - T0)) ** 0.85
        return tr.apply(img, head, fade=1 - 0.4 * smooth(1.6, 3.2, t))

    def rig(r, t):
        r.wave(r.blob(0.15, 0.60, 0.20, 0.25), ax=11, ay=3, ky=2.0, t=t, speed=1.8)
        banners(r, t, [(0.74, 0.30), (0.855, 0.28), (0.95, 0.27)], 5)
        water_rig(r, t, 0.80, 3)

    def extra(ctx, v):
        t = ctx.t
        lay = np.zeros_like(v)
        if T0 <= t <= T1 + 0.25:
            head = 1.0 * clamp((t - T0) / (T1 - T0))
            tx, ty = tr.tip(head)
            x, y = ctx.map(tx, ty)
            flare(lay, (x, y), 110 * ctx.zoom * (1 - 0.5 * smooth(T1, T1 + 0.25, t)), (255, 250, 245), 1.0, 0.4)
            sparks(lay, (x, y), t, T1 - 0.05, n=30, speed=(200, 700), life=(0.15, 0.5), grav=500, color=(240, 240, 255), seed=8)
        droplets(lay, ctx.map(0.18, 0.88), t, TM + 0.05, n=50, scale=ctx.zoom, seed=9)
        ripples(lay, ctx.map(0.2, 0.92), t, TM, n=3, dur=1.8, rmax=(260 * ctx.zoom, 55 * ctx.zoom))
        return add_glow(v, lay, 0.9, 7)

    cam = Camera([(0, 0.48, 0.52, 1.0, 0, "io"), (T0, 0.47, 0.52, 1.0, 0, "in"), (T1 + 0.2, 0.60, 0.48, 1.1, -0.7, "out"), (dur, 0.60, 0.49, 1.14, -0.4)],
                 shake=[(T0 + 0.1, 0.6, 8, 15)], hand=0.5, seed=7)
    return scene("low-stance-blade-arc", dur, cam, rig, mist=(0.6, 0.9, SILV, 0.15), leaves=(18, PET), extra=extra, plate_fn=plate_fn, seed=7)


# ------------------------------------------------------------------ S32 blades meeting (peak of the exchange)
def blades(dur):
    P = Plate.from_slug("blades-meeting")
    tr = Trail(P.img, mode="x", thr=170, min_area=900, region=(0.0, 0.15, 0.95, 0.90), grow=4)
    T1, TI = 0.34, 0.36
    pet = Drift(40, 55, area=(0, 0.1, 1, 0.9), vx=(-80, 90), vy=(-60, 40), life=(2, 4), size=(1.5, 4), wob=(8, 24))

    def plate_fn(img, t, f):
        head = 1.04 * clamp(t / T1) ** 0.8
        return tr.apply(img, head, fade=1 - 0.5 * smooth(1.4, 3.0, t))

    def rig(r, t):
        trem = math.sin(2 * math.pi * 22 * t) * math.exp(-max(0, t - TI) * 2.2) * 1.4 if t >= TI else 0
        r.shift(r.blob(0.40, 0.50, 0.25, 0.30), dx=-8 * smooth(0, TI, t) + trem)
        r.shift(r.blob(0.85, 0.45, 0.18, 0.30), dx=8 * smooth(0, TI, t) - trem)
        r.wave(r.blob(0.30, 0.40, 0.15, 0.2), ax=5, ay=3, ky=2.4, t=t, speed=1.8)
        water_rig(r, t, 0.84, 2.5)

    def extra(ctx, v):
        t = ctx.t
        lay = np.zeros_like(v)
        tx, ty = tr.tip(0.96)
        c = ctx.map(tx, ty)
        if t >= TI:
            sparks(lay, c, t, TI, n=120, speed=(300, 1400), life=(0.2, 0.9), grav=700, color=(235, 240, 255), seed=2, width=2, scale=ctx.zoom)
            shock_ring(lay, c, t, TI, 0.5, 14, 360 * ctx.zoom, 8)
            speed_lines(lay, c, t, TI, 0.3, n=40, r_in=0.08, color=(235, 240, 250))
            flare(lay, c, 150 * ctx.zoom * (1.0 if t < TI + 0.25 else 0.5 + 0.3 * math.sin(t * 36)), (240, 245, 255), 1.0, 0.3)
            droplets(lay, ctx.map(0.5, 0.9), t, TI + 0.05, n=40, scale=ctx.zoom, seed=11)
        elif t > 0.1:
            flare(lay, ctx.map(*tr.tip(clamp(t / T1))), 90 * ctx.zoom, (240, 245, 255), 0.9, 0.3)
        draw_leaves(v, pet, t, scale=ctx.zoom, palette=PET, kind="petal")
        v = flash(v, t, TI, (240, 245, 255), 0.9, 0.12)
        return add_glow(v, lay, 0.9, 7)

    cam = Camera([(0, 0.44, 0.50, 1.0, 0, "in"), (TI, 0.50, 0.48, 1.05, 0, "out"), (dur, 0.56, 0.47, 1.13, 0.4)], shake=[(TI, 0.7, 11, 16)], hand=0.6, seed=8)
    return scene("blades-meeting", dur, cam, rig, mist=(0.55, 0.9, SILV, 0.12), moon=(0.69, 0.10, 280, (150, 140, 130), 0.08), extra=extra, plate_fn=plate_fn, seed=9)


# ------------------------------------------------------------------ S33 leaping strike
def leaping(dur):
    P = Plate.from_slug("leaping-strike")
    tr = Trail(P.img, mode="x", thr=168, min_area=350, region=(0.5, 0.0, 1.0, 0.5), grow=4)
    T0, T1 = 0.55, 0.95
    pet = Drift(34, 57, area=(0, 0, 1, 0.9), vx=(-60, 60), vy=(-40, 50), life=(2, 4), size=(1.5, 4), wob=(8, 24))

    def plate_fn(img, t, f):
        return tr.apply(img, 1.05 * clamp((t - T0) / (T1 - T0)), fade=1 - 0.5 * smooth(1.8, 3.2, t))

    def rig(r, t):
        u = clamp(t / 2.2)
        r.shift(r.blob(0.66, 0.20, 0.12, 0.17), dx=14 * u, dy=-28 * math.sin(math.pi * u) ** 0.8)    # the leap arc
        r.rotate(r.blob(0.66, 0.20, 0.12, 0.17), (0.66, 0.22), -4 * math.sin(math.pi * u))
        r.wave(r.blob(0.62, 0.15, 0.10, 0.10), ax=5, ay=3, ky=3, t=t, speed=2.0)
        r.shift(r.blob(0.15, 0.55, 0.14, 0.25), dx=2.5 * math.sin(2 * math.pi * t * 1.4), dy=1.5 * math.sin(2 * math.pi * t * 1.9))
        r.shift(r.blob(0.78, 0.72, 0.15, 0.20), dx=-2.5 * math.sin(2 * math.pi * t * 1.2))
        banners(r, t, [(0.86, 0.34)], 5)

    def extra(ctx, v):
        t = ctx.t
        lay = np.zeros_like(v)
        if T0 <= t <= T1 + 0.3:
            x, y = ctx.map(*tr.tip(clamp((t - T0) / (T1 - T0))))
            flare(lay, (x, y), 100 * ctx.zoom, (245, 245, 255), 1.0, 0.3)
        speed_lines(lay, ctx.map(0.7, 0.3), t, T0, 0.35, n=26, r_in=0.25, color=(210, 215, 235))
        draw_leaves(v, pet, t, scale=ctx.zoom, palette=PET, kind="petal")
        return add_glow(v, lay, 0.8, 6)

    cam = Camera([(0, 0.50, 0.58, 1.04, 0, "io"), (1.1, 0.55, 0.40, 1.1, 0.5, "io"), (dur, 0.53, 0.46, 1.06, 0)], shake=[(T0, 0.4, 5, 13)], hand=0.5, seed=9)
    return scene("leaping-strike", dur, cam, rig, mist=(0.6, 0.9, SILV, 0.14), moon=(0.77, 0.12, 280, (150, 140, 130), 0.08), extra=extra, plate_fn=plate_fn, seed=13)


# ------------------------------------------------------------------ S34 full-moon slash
def full_moon(dur):
    P = Plate.from_slug("full-moon-slash")
    tr = Trail(P.img, mode="circle", thr=168, min_area=1500, region=(0.0, 0.35, 0.82, 0.96), grow=5)
    pw, ph = P.w, P.h
    T0, T1 = 0.60, 1.25
    pet = Drift(46, 61, area=(0, 0, 1, 0.9), vx=(-90, 90), vy=(-70, 40), life=(2, 4), size=(1.5, 4.5), wob=(8, 24))
    print("[full-moon-slash] fitted circle:", getattr(tr, "cx", None), getattr(tr, "cy", None), getattr(tr, "R", None))

    def head_at(t):
        return 1.05 * EASE["io"](clamp((t - T0) / (T1 - T0)))

    def plate_fn(img, t, f):
        return tr.apply(img, head_at(t), fade=1 - 0.3 * smooth(2.8, 4.2, t))

    def rig(r, t):
        a = smooth(0.2, T0, t) - smooth(T0, T1, t) * 0.0
        r.shift(r.blob(0.30, 0.55, 0.20, 0.30), dx=-6 * smooth(0.0, T0, t) + 18 * smooth(T0, T1, t), dy=3 * smooth(0, T0, t) - 3 * smooth(T0, T1, t))  # coil -> release
        r.rotate(r.blob(0.30, 0.50, 0.15, 0.25), (0.30, 0.75), -2.5 * smooth(0, T0, t) + 5 * smooth(T0, T1, t))
        r.wave(r.blob(0.22, 0.40, 0.12, 0.2), ax=7, ay=3, ky=2.4, t=t, speed=2.0)
        e = EASE["out"](clamp((t - T1 + 0.15) / 1.7))
        r.shift(r.blob(0.86, 0.28, 0.11, 0.24), dx=60 * e, dy=-42 * e)                          # opponent flung by the cut
        r.rotate(r.blob(0.86, 0.28, 0.11, 0.24), (0.86, 0.30), 16 * e)
        water_rig(r, t, 0.84, 2.8)

    def extra(ctx, v):
        t = ctx.t
        lay = np.zeros_like(v)
        h = head_at(t)
        if T0 <= t <= T1 + 0.2:
            x, y = ctx.map(*tr.tip(clamp(h)))
            flare(lay, (x, y), 130 * ctx.zoom, (250, 250, 255), 1.0, 0.35)
        if hasattr(tr, "R") and t > T1:
            mean, rmin, rmax = tr.arc
            end = math.degrees(mean + rmax)
            span = 2 * math.pi - (rmax - rmin)
            p = EASE["out"](clamp((t - T1) / 1.0))
            c = ctx.map(tr.cx / pw, tr.cy / ph)
            R = int(tr.R * ctx.zoom)
            if 0 < R < 12000:
                fade = 1 - smooth(2.4, 3.6, t)
                cv2.ellipse(lay, (int(c[0]), int(c[1])), (R, R), 0, end, end + math.degrees(span) * p,
                            (190 * fade, 200 * fade, 215 * fade), max(1, int(3 * ctx.zoom)), cv2.LINE_AA)
        if t >= T1 - 0.1:
            sparks(lay, ctx.map(0.86, 0.34), t, T1 - 0.1, n=60, speed=(150, 800), life=(0.4, 1.2), grav=600, color=(40, 40, 230), seed=3, width=3, scale=ctx.zoom)
            sparks(lay, ctx.map(0.86, 0.34), t, T1 - 0.1, n=30, speed=(150, 600), life=(0.2, 0.7), grav=500, color=(240, 240, 255), seed=4, width=2, scale=ctx.zoom)
        droplets(lay, ctx.map(0.25, 0.92), t, T0 + 0.05, n=60, scale=ctx.zoom, seed=17)
        ripples(lay, ctx.map(0.3, 0.93), t, T0, n=3, dur=2.0, rmax=(300 * ctx.zoom, 60 * ctx.zoom))
        draw_leaves(v, pet, t, scale=ctx.zoom, palette=PET, kind="petal")
        v = flash(v, t, T1 - 0.02, (235, 240, 255), 0.5, 0.1)
        return add_glow(v, lay, 1.0, 8)

    cam = Camera([(0, 0.46, 0.55, 1.14, 0, "io"), (T0, 0.44, 0.56, 1.10, 0, "in"), (T1, 0.50, 0.50, 1.02, 0.5, "out"), (dur, 0.50, 0.50, 1.0, 0)],
                 shake=[(T1 - 0.05, 0.7, 12, 15)], hand=0.5, seed=10)
    return scene("full-moon-slash", dur, cam, rig, mist=(0.6, 0.92, SILV, 0.12), moon=(0.63, 0.06, 260, (150, 140, 130), 0.08), extra=extra, plate_fn=plate_fn, seed=19)


# ------------------------------------------------------------------ S36 aftermath: lone stand
def aftermath(dur):
    pet = Drift(22, 65, area=(0, 0, 1, 0.8), vx=(-20, 30), vy=(15, 45), life=(5, 9), size=(1.5, 3.2), wob=(8, 26))

    def rig(r, t):
        r.wave(r.blob(0.50, 0.68, 0.12, 0.18), ax=5, ay=1.5, ky=2.2, t=t, speed=0.7)         # cloak tatters
        r.wave(r.blob(0.46, 0.40, 0.06, 0.05), ax=4, ay=2.5, ky=3, t=t, speed=1.1)
        r.scale(r.blob(0.51, 0.55, 0.07, 0.16), (0.51, 0.8), 1 + 0.006 * math.sin(2 * math.pi * t / 3.2))   # slow exhausted breath
        water_rig(r, t, 0.84, 1.6)

    def extra(ctx, v):
        t = ctx.t
        lay = np.zeros_like(v)
        for k in range(3):
            t0 = 0.6 + k * 2.6
            u = (t - t0) / 0.55
            if 0 <= u <= 1:                                     # a drop falls from the tip of the blade
                a = ctx.map(0.745, 0.76)
                b = ctx.map(0.745, 0.93)
                y = a[1] + (b[1] - a[1]) * u * u
                cv2.circle(lay, (int(a[0]), int(y)), max(1, int(3 * ctx.zoom)), (225, 230, 235), -1, cv2.LINE_AA)
            ripples(lay, ctx.map(0.745, 0.93), t, t0 + 0.55, n=3, dur=2.0, rmax=(120 * ctx.zoom, 26 * ctx.zoom), color=(190, 195, 205))
        draw_leaves(v, pet, t, scale=ctx.zoom, palette=PET, kind="petal")
        return add_glow(v, lay, 0.8, 5)

    return scene("aftermath-lone-stand", dur, std_cam(dur, (0.5, 0.52, 1.15), (0.5, 0.5, 1.0), 0.4), rig,
                 mist=(0.6, 0.95, SILV, 0.22, (10, -1)), moon=(0.75, 0.15, 300, (150, 140, 130), 0.09), extra=extra,
                 post=lambda t: dict(gain=(1, 1, 1.0), bloom=0.25, bloom_thr=190, vig=0.42, grain=3), seed=23)


BUILDERS = {"S29": hunter, "S30": lunge, "S31": low_arc, "S32": blades, "S33": leaping, "S34": full_moon,
            "S35": lambda d: torii(d, False), "S36": aftermath}
