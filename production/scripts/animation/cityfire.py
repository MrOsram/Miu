"""S19-S24 — The burning-city progression as ONE coordinated sequence.

The six panoramas share camera geography. They are registered to each other and morphed with
fire-propagation reveal maps (ignition-time fields: window->floors->roofs->columns->everything),
with intermediate states, procedural flame tongues, smoke volume, embers, ash and falling fragments
animated on top. One continuous clock drives all six shots."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *
from shots_fire import _fw

SLUGS = ["moon-over-the-sleeping-city", "one-window-lit", "flames-climb-the-pagoda", "burning-from-within",
         "columns-of-smoke", "the-city-consumed"]
MOON = (0.565, 0.21)
_ENG = {}


class Engine:
    def __init__(self, Tb):
        self.Tb, self.Wm = Tb, min(2.8, Tb * 0.5)
        imgs = [load(s) for s in SLUGS]
        P0 = Plate(imgs[0])
        self.P = P0
        pw, ph = P0.w, P0.h
        self.pl = [P0.img]
        ref = cv2.GaussianBlur(cv2.cvtColor(P0.img, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 3)
        for i in range(1, 6):
            r = cv2.resize(imgs[i], (pw, ph), interpolation=cv2.INTER_LANCZOS4)
            g = cv2.GaussianBlur(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 3)
            (dx, dy), _ = cv2.phaseCorrelate(ref, g)
            print(f"[cityfire] registration {SLUGS[i]}: dx={dx:.2f} dy={dy:.2f}")
            if 0.6 < max(abs(dx), abs(dy)) < 5:
                r = cv2.warpAffine(r, np.float32([[1, 0, -dx], [0, 1, -dy]]), (pw, ph), borderMode=cv2.BORDER_REFLECT)
            self.pl.append(r)
        self.fw = [_fw(p, exclude=[(MOON[0], MOON[1], 0.085)]) for p in self.pl]
        self.fws = [cv2.resize(m, (pw // 4, ph // 4)) for m in self.fw]
        self.tau = [self._tau(i) for i in range(5)]
        self.anch = [sample_points(cv2.resize(self.fw[i + 1], (480, 270)), 8 + 7 * i, 70 + i, 0.7) for i in range(5)]
        self.noise = Noise(270, 480, seed=5, cells=5)
        self.sky = Noise(135, 240, seed=6, cells=4)
        self.smk = Noise(135, 240, seed=7, cells=3, octaves=4)
        self.rig = Rig(pw, ph)
        self.emb = Drift(320, 81, area=(0, 0.25, 1, 1), vx=(-40, 70), vy=(-170, -40), life=(1.8, 4.2), size=(1, 3))
        self.ash = Drift(140, 82, area=(0, 0, 1, 0.9), vx=(-25, 30), vy=(15, 60), life=(3, 7), size=(1.2, 2.6))
        self.frag = Drift(16, 83, area=(0.1, 0, 0.9, 0.5), vx=(-30, 50), vy=(70, 190), life=(2, 4), size=(2.5, 5))
        D = 6 * Tb
        self.cam = Camera([(0, 0.36, 0.5, 1.0, 0, "io"), (D * 0.45, 0.52, 0.5, 1.12, 0, "io"), (D * 0.8, 0.60, 0.5, 1.2, 0, "io"), (D, 0.52, 0.5, 1.04, 0)],
                          shake=[(5 * Tb - 1.0, 1.8, 5.5, 9), (4 * Tb - 0.6, 1.2, 3.0, 8)], hand=0.8, seed=4)
        self.mask = band_mask_sky(P0.rect[3], P0.rect[2])

    def _tau(self, i):
        pw, ph = self.P.w, self.P.h
        X, Y = np.meshgrid(np.linspace(0, 1, pw, dtype=np.float32), np.linspace(0, 1, ph, dtype=np.float32))
        n = cv2.resize(Noise(135, 480, seed=50 + i, cells=5).tex, (pw, ph))
        if i == 0:
            d = np.hypot(X - 0.77, (Y - 0.45) * 0.5)
            t = d / d.max() * 0.8 + n * 0.25
        elif i == 1:
            t = (1 - Y) * 0.75 + n * 0.4 + (1 - X) * 0.1          # fire climbs from the base upward
        elif i == 2:
            pts = [(0.77, 0.45), (0.78, 0.62), (0.68, 0.38), (0.20, 0.60), (0.45, 0.55)]  # ignites at windows
            d = np.min([np.hypot(X - a, (Y - b) * 0.6) for a, b in pts], 0)
            t = d / d.max() * 0.8 + n * 0.3
        elif i == 3:
            col = cv2.resize(Noise(12, 240, seed=60, cells=8, octaves=3).tex, (pw, ph))   # vertical smoke columns
            t = col * 0.7 + (1 - Y) * 0.35
        else:
            t = (1 - Y) * 0.55 + n * 0.45 + X * 0.1
        t = t - t.min()
        return (t / t.max()).astype(np.float32)

    def where(self, T):
        Tb, Wm = self.Tb, self.Wm
        for i in range(5):
            c = (i + 1) * Tb
            if c - Wm / 2 <= T <= c + Wm / 2:
                return i, smooth(0, 1, (T - (c - Wm / 2)) / Wm)
        j = sum(1 for k in range(5) if T > (k + 1) * Tb + Wm / 2)
        return j, None

    def render(self, T, f):
        P = self.P
        j, p = self.where(T)
        if p is None:
            img, fw, L = self.pl[j], self.fw[j], j / 5.0
            fws = self.fws[j]
            front = None
            a_set = [(j - 1, 1.0)] if j >= 1 else []
        else:
            a = np.clip((p * 1.3 - self.tau[j]) / 0.3, 0, 1)
            img = blend_mask(self.pl[j], self.pl[j + 1], a)
            front = a * (1 - a) * 4
            fw = self.fw[j] * (1 - a) + self.fw[j + 1] * a
            fws = self.fws[j] * (1 - p) + self.fws[j + 1] * p
            L = (j + p) / 5.0
            a_set = [(j - 1, 1 - p), (j, p)]
        r = self.rig
        r.reset()
        r.haze(fws, self.noise, 2.0 + 3.0 * L, T, speed=(8, -34))
        r.haze(r.blob(0.5, 0.15, 0.7, 0.17), self.sky, 2.5 + 2 * L, T, speed=(5, -2))
        img = fire_glow_plate(img, fw, self.noise, T, amp=18 + 55 * L, speed=(8, -30))
        if front is not None and j >= 1:
            col = np.array([0.10, 0.45, 1.0], np.float32)
            add = (front * 120)[..., None] * col
            img = np.clip(img.astype(np.float32) + add, 0, 255).astype(np.uint8)
        img = r.apply(img)
        M = self.cam.matrix(P.w, P.h, P.rect, T)
        rw, rh = P.rect[2], P.rect[3]
        view = cv2.warpAffine(img, M, (rw, rh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ctx = Ctx(view, T, f, M, (P.w, P.h), P.rect)
        # smoke volume increasingly obscures the moon
        sc = (lerp(70, 22, L), lerp(62, 24, L), lerp(72, 30, L))
        view = smoke_overlay(view, self.smk, T, self.mask, color=sc, alpha=0.08 + 0.42 * L, speed=(7, -20), thr=0.40, soft=0.3)
        lay = np.zeros_like(view)
        for (k, wgt) in a_set:
            if 0 <= k < 5 and wgt > 0.03:
                flame_tongues(lay, ctx, self.anch[k], T, strength=0.55 * wgt)
        draw_embers(lay, self.emb, T, color=(25, 120, 255), intensity=0.5 + 0.5 * L, scale=ctx.zoom, frac=0.05 + 0.95 * L)
        draw_embers(lay, self.frag, T, color=(15, 90, 255), intensity=1.0, scale=ctx.zoom * 1.4, frac=smooth(0.35, 0.9, L))
        mx, my = ctx.map(*MOON)
        radial_glow(view, (mx, my), 240 * ctx.zoom, (8, 20, 140), (0.30 - 0.12 * L) * (0.85 + 0.15 * math.sin(T * 1.2)))
        view = add_glow(view, lay, 0.65, 8)
        draw_specks(view, self.ash, T, color=(12, 12, 16), alpha=0.65, scale=ctx.zoom)
        view = grade(view, gain=(1, 1, 1.0 + 0.02 * L), bloom=0.15 + 0.2 * L, bloom_thr=170, vig=0.4, grain=3.2, seed=f,
                     exposure=1 + 0.05 * L * math.sin(T * 8.3) + 0.03 * L * math.sin(T * 21.0))
        return compose_frame(view, P.rect)


def band_mask_sky(rh, rw):
    ys = np.linspace(0, 1, rh // 2, dtype=np.float32)
    prof = 1 - np.array([smooth(0.45, 0.85, y) for y in ys], np.float32) * 0.6
    return np.repeat(prof[:, None], rw // 2, 1)


class FireShot:
    def __init__(self, k, Tb):
        self.k, self.Tb = k, Tb
        key = round(Tb, 3)
        if key not in _ENG:
            _ENG[key] = Engine(Tb)
        self.eng = _ENG[key]
        self.frames = int(round(Tb * FPS))

    def render(self, f):
        return self.eng.render(self.k * self.Tb + f / FPS, f)


BUILDERS = {f"S{19 + k}": (lambda d, k=k: FireShot(k, d)) for k in range(6)}
