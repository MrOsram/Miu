"""Sequence 03 (S13-S17 landscapes / duel prelude) and Sequence 05 (S25-S28 character acting)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *
from shots_rift import band_mask
from shots_fire import _fw


def scene(slug, dur, cam, rig_fn, mist=None, leaves=None, moon=None, fire=None, post=None, extra=None, plate_fn=None, seed=1, specks=None):
    """Generic painted-landscape shot with layered environmental animation."""
    P = Plate.from_slug(slug)
    noise = Noise(270, 480, seed=seed, cells=4)
    mask = band_mask(P.rect[3], P.rect[2], *mist[:2]) if mist else None
    lv = Drift(leaves[0], seed + 3, area=(0, 0, 1, 0.65), vx=(-30, 45), vy=(25, 70), life=(4, 8), size=(1.5, 3.2), wob=(10, 30)) if leaves else None
    fwm = _fw(P.img, exclude=(fire[4] if len(fire) > 4 else ()), region=fire[0], minv=fire[1], sat=fire[2]) if fire else None

    def pf(img, t, f):
        if fwm is not None:
            img = fire_glow_plate(img, fwm, noise, t, amp=fire[3], speed=(6, -26))
        return plate_fn(img, t, f) if plate_fn else img

    def frame(ctx):
        v, t = ctx.view, ctx.t
        if mist:
            v = smoke_overlay(v, noise, t, mask, color=mist[2], alpha=mist[3], speed=mist[4] if len(mist) > 4 else (14, -2), thr=0.4)
        if moon:
            mx, my = ctx.map(moon[0], moon[1])
            radial_glow(v, (mx, my), moon[2] * ctx.zoom, moon[3], moon[4] + 0.04 * math.sin(t * 1.3))
        if lv:
            draw_leaves(v, lv, t, scale=ctx.zoom, palette=leaves[1] if len(leaves) > 1 else ((30, 30, 175), (25, 25, 140), (40, 45, 200)))
        if specks:
            draw_specks(v, specks, t, color=(30, 30, 34), alpha=0.6, scale=ctx.zoom)
        if extra:
            r = extra(ctx, v)
            if r is not None:
                v = r
        return v

    return Shot(None, dur, cam, rig_fn, pf, frame, post or (lambda t: dict(gain=(1, 1, 1.01), bloom=0.28, bloom_thr=185, vig=0.38, grain=3)), plate=P)


GOLD = (130, 180, 210)
SILVER = (190, 175, 170)


# ------------------------------------------------------------------ S13 frame-033
def threshold(dur):
    def rig(r, t):
        r.wave(r.blob(0.18, 0.74, 0.14, 0.20), ax=7, ay=2, ky=2.4, t=t, speed=0.9)            # long cloak
        r.wave(r.blob(0.22, 0.30, 0.05, 0.06), ax=3, ay=2, ky=3, t=t, speed=1.2)              # hair
        r.scale(r.blob(0.2, 0.45, 0.08, 0.15), (0.2, 0.7), 1 + 0.005 * math.sin(2 * math.pi * t / 2.6))
        r.haze(r.blob(0.7, 0.5, 0.4, 0.4), Noise(100, 180, seed=2), 1.6, t, speed=(3, -2))
    return scene("frame-033", dur, std_cam(dur, (0.38, 0.58, 1.0), (0.46, 0.44, 1.16), 0.8), rig,
                 mist=(0.62, 1.0, (160, 160, 168), 0.26, (-12, -2)), moon=(0.545, 0.2, 320, (10, 20, 150), 0.14),
                 fire=((0.55, 0.15, 0.98, 0.62), 140, 60, 60, [(0.545, 0.2, 0.10)]), specks=Drift(30, 9, area=(0, 0, 1, 1), vx=(-20, 10), vy=(10, 35), life=(4, 8), size=(1, 2.4)), seed=4)


# ------------------------------------------------------------------ S14 approach to the fortress
def approach(dur):
    def rig(r, t):
        r.wave(r.blob(0.45, 0.58, 0.05, 0.08), ax=5, ay=2, ky=3, t=t, speed=1.4)             # cloak + scarf
        r.shift(r.blob(0.46, 0.56, 0.04, 0.10), dx=0.8 * math.sin(2 * math.pi * t / 2.4))       # idle weight shift
        for (u, v) in ((0.53, 0.53), (0.75, 0.60)):
            r.wave(r.blob(u, v, 0.03, 0.07), ax=5, ay=2.5, ky=3, t=t, speed=1.9, phase=u * 9)    # banners
        r.wave(r.blob(0.5, 0.92, 0.4, 0.06), ax=2.6, ay=0.8, ky=6, t=t, speed=1.0)             # grass
        r.wave(r.blob(0.18, 0.10, 0.20, 0.10), ax=3, ay=2, ky=2, t=t, speed=0.7)               # maple branch
        r.haze(r.lum_weight(P_.img, 0.45, 0.7) * r.blob(0.6, 0.35, 0.5, 0.25), Noise(100, 180, seed=3), 1.8, t, speed=(3, -2))
    P_ = Plate.from_slug("12-approach-to-the-fortress")
    s = scene("12-approach-to-the-fortress", dur, std_cam(dur, (0.40, 0.56, 1.0), (0.55, 0.50, 1.2), 0.7), rig,
              mist=(0.42, 0.78, GOLD, 0.2), leaves=(26,), moon=(0.78, 0.17, 330, (60, 110, 150), 0.14), seed=6)
    return s


# ------------------------------------------------------------------ S15 katana and the castle (blade glint travels along the steel)
def katana(dur):
    A, B = (0.42, 0.67), (1.0, 0.49)

    def rig(r, t):
        r.shift(r.blob(0.30, 0.68, 0.13, 0.09), dx=0.8 * math.sin(2 * math.pi * t / 2.8), dy=1.4 * math.sin(2 * math.pi * t / 2.1))   # hand tremor / breath
        r.wave(r.blob(0.14, 0.80, 0.12, 0.12), ax=5, ay=3, ky=2.4, t=t, speed=1.2)
        r.wave(r.blob(0.14, 0.12, 0.22, 0.10), ax=3.5, ay=2.5, ky=2, t=t, speed=0.8)           # maple branch
        r.wave(r.blob(0.40, 0.50, 0.05, 0.08), ax=4, ay=3, ky=3, t=t, speed=1.7)               # tied ribbon

    def extra(ctx, v):
        lay = np.zeros_like(v)
        s = (ctx.t / 2.7) % 1.0
        for k, (cyc, amp) in enumerate(((0, 1.0),)):
            u = 0.04 + 0.92 * EASE["io"](s)
            p = (lerp(A[0], B[0], u), lerp(A[1], B[1], u))
            x, y = ctx.map(*p)
            f_ = math.sin(math.pi * clamp(s * 1.05)) ** 1.5 * amp
            flare(lay, (x, y), 90 * ctx.zoom * f_, (255, 255, 255), f_, 0.2)
            # soft sheen along the edge behind the glint
            x0, y0 = ctx.map(lerp(A[0], B[0], max(0, u - 0.22)), lerp(A[1], B[1], max(0, u - 0.22)))
            cv2.line(lay, (int(x0), int(y0)), (int(x), int(y)), (200 * f_, 205 * f_, 210 * f_), max(1, int(4 * ctx.zoom)), cv2.LINE_AA)
        return add_glow(v, lay, 0.9, 6)

    return scene("11-katana-and-the-castle", dur, std_cam(dur, (0.5, 0.52, 1.0), (0.58, 0.47, 1.15), 0.6), rig,
                 mist=(0.45, 0.8, SILVER, 0.18), leaves=(22,), moon=(0.8, 0.17, 320, (130, 150, 160), 0.12), extra=extra, seed=9)


# ------------------------------------------------------------------ S16 lone warrior and patrol (reflective water)
def patrol(dur):
    def rig(r, t):
        step = abs(math.sin(math.pi * t / 0.85))
        r.shift(r.blob(0.29, 0.62, 0.05, 0.16), dx=1.0 * math.sin(2 * math.pi * t / 1.7), dy=-3 * step)
        r.shift(r.blob(0.29, 0.77, 0.04, 0.05), dx=4 * math.sin(2 * math.pi * t / 1.7))
        r.wave(r.blob(0.27, 0.55, 0.04, 0.06), ax=4, ay=2, ky=3.5, t=t, speed=1.6)              # scarf / cloak
        for u in (0.74, 0.85, 0.94):                                                            # spearmen idle
            r.shift(r.blob(u, 0.64, 0.025, 0.12), dx=0.8 * math.sin(2 * math.pi * t / 3.0 + u * 20))
        for u, v in ((0.755, 0.40), (0.87, 0.38), (0.985, 0.37)):                                # clan banners
            r.wave(r.blob(u, v, 0.028, 0.07), ax=5, ay=2, ky=3, t=t, speed=1.8, phase=u * 12)
        water = r.poly([(0, 0.73), (1, 0.73), (1, 1), (0, 1)], blur=0.01)
        r.ripple(water, 2.6, t, k=55, speed=0.9)                                                 # reflective surface
        r.wave(r.blob(0.06, 0.15, 0.1, 0.12), ax=2.5, ay=1.5, ky=2, t=t, speed=0.8)

    return scene("10-lone-warrior-and-patrol", dur, std_cam(dur, (0.40, 0.56, 1.0), (0.54, 0.55, 1.15), 0.5), rig,
                 mist=(0.45, 0.78, (190, 175, 175), 0.16), leaves=(16, ((50, 50, 130), (40, 40, 110))), moon=(0.78, 0.17, 320, (130, 150, 160), 0.12), seed=12)


# ------------------------------------------------------------------ S17 clash under the moon
def clash(dur):
    P = Plate.from_slug("09-clash-under-the-moon")
    star = Trail(P.img, mode="x", thr=205, min_area=250, region=(0.40, 0.36, 0.60, 0.62), cool=False, grow=7)
    T_I = 0.75
    pet = Drift(18, 77, area=(0, 0, 1, 0.7), vx=(-30, 40), vy=(20, 60), life=(4, 7), size=(1.4, 3))

    def plate_fn(img, t, f):
        return star.apply(img, 2.0 if t >= T_I else -1.0, feather=0.01)

    def rig(r, t):
        u = EASE["in"](clamp(t / T_I))
        post = max(0.0, t - T_I)
        trem = math.sin(2 * math.pi * 19 * t) * math.exp(-post * 1.6) * 1.2 if t >= T_I else 0
        r.shift(r.blob(0.335, 0.55, 0.07, 0.20), dx=15 * u + trem, dy=-1.5 * math.sin(math.pi * clamp(t / T_I)))
        r.shift(r.blob(0.65, 0.55, 0.08, 0.20), dx=-15 * u - trem, dy=-1.5 * math.sin(math.pi * clamp(t / T_I)))
        r.wave(r.blob(0.32, 0.45, 0.04, 0.06), ax=4, ay=2, ky=3, t=t, speed=1.8)
        r.wave(r.blob(0.67, 0.45, 0.05, 0.07), ax=4, ay=2, ky=3, t=t, speed=1.6, phase=2)
        water = r.poly([(0, 0.74), (1, 0.74), (1, 1), (0, 1)], blur=0.01)
        r.ripple(water, 2.2, t, k=60, speed=1.0)

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        c = ctx.map(0.49, 0.48)
        if t >= T_I:
            sparks(lay, c, t, T_I, n=110, speed=(300, 1300), life=(0.2, 0.9), grav=700, color=(210, 235, 255), seed=2, width=2, scale=ctx.zoom)
            sparks(lay, c, t, T_I + 0.55, n=40, speed=(150, 600), life=(0.2, 0.6), grav=500, color=(200, 230, 255), seed=6, width=2, scale=ctx.zoom)
            shock_ring(lay, c, t, T_I, 0.55, 14, 340 * ctx.zoom, 7)
            speed_lines(lay, c, t, T_I, 0.28, n=34, r_in=0.1, color=(230, 235, 245))
            fl = 1.0 if t < T_I + 0.3 else 0.55 + 0.35 * math.sin(t * 40)
            flare(lay, c, 120 * ctx.zoom * fl, (235, 245, 255), 1.0, 0.25)
            for (u, vv) in ((0.335, 0.80), (0.65, 0.80)):
                ripples(lay, ctx.map(u, vv), t, T_I + 0.05, n=3, dur=2.0, rmax=(190 * ctx.zoom, 40 * ctx.zoom))
                droplets(lay, ctx.map(u, vv - 0.02), t, T_I + 0.02, n=26, scale=ctx.zoom, seed=int(u * 100))
        v = flash(v, t, T_I, (235, 245, 255), 0.85, 0.12)
        mx, my = ctx.map(0.57, 0.22)
        radial_glow(v, (mx, my), 300 * ctx.zoom, (110, 160, 190), 0.12 + 0.04 * math.sin(t * 1.2))
        draw_leaves(v, pet, t, scale=ctx.zoom)
        return add_glow(v, lay, 0.85, 7)

    cam = Camera([(0, 0.50, 0.52, 1.0, 0, "in"), (T_I, 0.50, 0.50, 1.045, 0, "out"), (dur, 0.50, 0.49, 1.09, 0)], shake=[(T_I, 0.7, 9, 15)], hand=0.5, seed=5)
    return Shot(None, dur, cam, rig, plate_fn, frame, lambda t: dict(gain=(1, 1, 1.0), bloom=0.3, bloom_thr=185, vig=0.36, grain=3), plate=P)


# ------------------------------------------------------------------ character acting (tears, blinking, breath, hair)
def face_shot(slug, dur, eyes, blinks, tears, hair, jaw, breath, cam, seed, fire_region, post_exp=0.03, wind=-120, skin=None):
    P = Plate.from_slug(slug)
    fw = _fw(P.img, region=fire_region, minv=120, sat=60)
    fws = cv2.resize(fw, (P.w // 4, P.h // 4))
    noise = Noise(270, 480, seed=seed, cells=5)
    emb = Drift(130, seed + 1, area=(0, 0.2, 1, 1), vx=(wind * 1.4, wind * 0.3), vy=(-90, -10), life=(1.5, 3.5), size=(1, 2.8))
    ash = Drift(50, seed + 2, area=(0, 0, 1, 0.8), vx=(wind * 0.8, wind * 0.2), vy=(10, 45), life=(3, 6), size=(1.2, 2.6))

    def plate_fn(img, t, f):
        img = fire_glow_plate(img, fw, noise, t, amp=45, speed=(8, -30))
        for e, times in zip(eyes, blinks):
            c = blink_curve(t, times, 0.24)
            if c > 0.02:
                img = blink(img, e, c, skin=skin)
        return img

    def rig(r, t):
        r.haze(fws, noise, 3.2, t, speed=(10, -30))
        for (u, v, rx, ry, ax, ay, sp) in hair:
            r.wave(r.blob(u, v, rx, ry), ax=ax, ay=ay, ky=2.4, t=t, speed=sp, phase=u * 7)
        ju, jv, jr1, jr2, jamp, jper = jaw
        r.shift(r.blob(ju, jv, jr1, jr2), dy=jamp * (0.5 + 0.5 * math.sin(2 * math.pi * t / jper)))
        bu, bv = breath
        r.scale(r.blob(bu, bv, 0.4, 0.14), (bu, 1.0), 1 + 0.009 * math.sin(2 * math.pi * t / 2.0))
        r.shift(r.blob(0.5, 0.5, 0.3, 0.45), dx=0.5 * math.sin(2 * math.pi * 6.5 * t), dy=0.6 * math.sin(2 * math.pi * 5.3 * t))  # sob tremor

    def frame(ctx):
        v, t = ctx.view, ctx.t
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(30, 130, 255), intensity=0.9, scale=ctx.zoom)
        v = add_glow(v, lay, 0.7, 6)
        draw_specks(v, ash, t, color=(14, 12, 16), alpha=0.6, scale=ctx.zoom)
        for (path, t0, d) in tears:
            tear(v, ctx, path, t, t0, d, size=1.0, grow=0.5)
        return v

    return Shot(None, dur, cam, rig, plate_fn, frame,
                lambda t: dict(gain=(1, 1, 1.02), bloom=0.25, bloom_thr=185, vig=0.4, grain=3.2,
                               exposure=1 + post_exp * math.sin(t * 8.7) + 0.02 * math.sin(t * 19)), plate=P)


def girl_tears(dur):
    return face_shot("girl-in-tears", dur,
                     eyes=[(0.447, 0.27, 0.040, 0.034, 0), (0.626, 0.34, 0.040, 0.034, 8)], blinks=[[1.8, 4.7], [1.8, 4.7]],
                     tears=[([(0.436, 0.335), (0.430, 0.42), (0.425, 0.52), (0.43, 0.60)], 1.0, 2.8),
                            ([(0.615, 0.405), (0.612, 0.48), (0.60, 0.58)], 2.3, 2.6),
                            ([(0.436, 0.335), (0.431, 0.43), (0.427, 0.52)], 4.5, 1.6)],
                     hair=[(0.12, 0.40, 0.15, 0.40, 7, 3, 0.9), (0.50, 0.08, 0.30, 0.10, 3, 2, 0.8), (0.80, 0.35, 0.10, 0.30, 5, 2, 1.1)],
                     jaw=(0.55, 0.66, 0.07, 0.08, 3.5, 1.15), breath=(0.5, 0.95),
                     cam=std_cam(dur, (0.5, 0.5, 1.0), (0.50, 0.48, 1.14, 0.4), 0.7), seed=21, fire_region=(0.66, 0.0, 1.0, 1.0))


def final_girl(dur):
    return face_shot("final-close-up-girl", dur,
                     eyes=[(0.545, 0.22, 0.040, 0.036, 6), (0.685, 0.31, 0.030, 0.034, 12)], blinks=[[1.6, 4.4], [1.6, 4.4]],
                     tears=[([(0.54, 0.31), (0.545, 0.41), (0.55, 0.52)], 0.8, 2.6), ([(0.545, 0.31), (0.55, 0.42), (0.553, 0.54)], 3.6, 2.0)],
                     hair=[(0.30, 0.40, 0.20, 0.40, 7, 3, 1.0), (0.55, 0.06, 0.25, 0.10, 3, 2, 0.8), (0.78, 0.30, 0.08, 0.25, 4, 2, 1.2)],
                     jaw=(0.565, 0.64, 0.08, 0.09, 3.2, 1.2), breath=(0.5, 0.95),
                     cam=std_cam(dur, (0.52, 0.5, 1.0), (0.54, 0.47, 1.14, -0.4), 0.7), seed=31, fire_region=(0.78, 0.0, 1.0, 1.0))


def final_boy(dur):
    return face_shot("final-close-up-boy", dur,
                     eyes=[], blinks=[],
                     tears=[([(0.44, 0.30), (0.442, 0.42), (0.446, 0.55)], 0.7, 2.8)],
                     hair=[(0.55, 0.06, 0.30, 0.12, 4, 3, 1.4), (0.80, 0.25, 0.10, 0.25, 5, 3, 1.6), (0.12, 0.70, 0.15, 0.2, 5, 3, 1.0)],
                     jaw=(0.60, 0.58, 0.09, 0.08, 3.5, 0.95), breath=(0.4, 0.95),
                     cam=std_cam(dur, (0.5, 0.5, 1.0), (0.52, 0.5, 1.12, 0.5), 0.8), seed=41, fire_region=(0.72, 0.0, 1.0, 1.0), post_exp=0.045)


# ------------------------------------------------------------------ S26 the giant hand (perspective: hand grows toward the lens, face stays)
def giant_hand(dur):
    P = Plate.from_slug("the-giant-hand")
    noise = Noise(270, 480, seed=17, cells=5)
    deb = Drift(36, 71, area=(0, 0, 1, 1), vx=(-160, -40), vy=(-30, 50), life=(1.5, 3.2), size=(2, 7), wob=(4, 14))
    emb = Drift(60, 72, area=(0, 0.2, 1, 1), vx=(-60, 10), vy=(-80, -10), life=(2, 4), size=(1, 2.2))
    shade = Noise(135, 240, seed=19, cells=3, octaves=3)

    def rig(r, t):
        pn = EASE["io"](clamp(t / dur))
        r.scale(r.blob(0.20, 0.45, 0.24, 0.50), (0.28, 0.55), 1 + 0.085 * pn)                 # hand approaches the camera
        r.shift(r.blob(0.12, 0.30, 0.15, 0.30), dx=-10 * pn)
        r.wave(r.blob(0.62, 0.32, 0.14, 0.30), ax=4, ay=3, ky=2.6, t=t, speed=0.5)              # tendrils
        r.wave(r.blob(0.80, 0.55, 0.10, 0.30), ax=3, ay=2.5, ky=2.6, t=t, speed=0.6, phase=2)
        r.scale(r.blob(0.62, 0.7, 0.2, 0.2), (0.62, 0.8), 1 + 0.005 * math.sin(2 * math.pi * t / 3.2))
        r.haze(r.lum_weight(P.img, 0.25, 0.5), noise, 2.4, t, speed=(5, -10))

    def frame(ctx):
        v, t = ctx.view, ctx.t
        v = smoke_overlay(v, shade, t, None, color=(0, 0, 3), alpha=0.35, speed=(3, 2), thr=0.5, soft=0.35)
        lay = np.zeros_like(v)
        draw_embers(lay, emb, t, color=(30, 60, 255), intensity=0.7, scale=ctx.zoom)
        x, y = ctx.map(0.67, 0.26)
        radial_glow(v, (x, y), 70 * ctx.zoom, (0, 0, 170), 0.55 + 0.3 * math.sin(2 * math.pi * 0.8 * t))
        v = add_glow(v, lay, 0.8, 6)
        draw_specks(v, deb, t, color=(10, 6, 12), alpha=0.92, scale=ctx.zoom * (1 + 0.5 * clamp(t / dur)))
        return v

    return Shot(None, dur, std_cam(dur, (0.5, 0.5, 1.0), (0.60, 0.45, 1.12), 0.6), rig, None, frame,
                lambda t: dict(gain=(1, 1, 1.03), bloom=0.25, bloom_thr=175, vig=0.5, grain=3.4), plate=P)


BUILDERS = {"S13": threshold, "S14": approach, "S15": katana, "S16": patrol, "S17": clash,
            "S25": girl_tears, "S26": giant_hand, "S27": final_girl, "S28": final_boy}
