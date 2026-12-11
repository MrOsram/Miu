"""Effects animation toolkit: particles, sparks, flames, smoke, glitch, sword trails,
tears, eyelids, energy veins, impact effects. Everything is stateless (function of t)."""
import math
import numpy as np, cv2
from core import *


def _frac(x):
    return x - np.floor(x)


# ------------------------------------------------------------------ drifting particles
class Drift:
    """Looping stateless particles (embers, ash, dust, petals, leaves). Area/vel in view fractions/px per s."""

    def __init__(self, n, seed, area=(0, 0, 1, 1), vx=(-10, 10), vy=(-60, -20), life=(2, 5), size=(1, 3), wob=(3, 18)):
        r = np.random.default_rng(seed)
        self.n = n
        self.x0 = r.uniform(area[0], area[2], n)
        self.y0 = r.uniform(area[1], area[3], n)
        self.area = area
        self.vx, self.vy = r.uniform(*vx, n), r.uniform(*vy, n)
        self.life = r.uniform(*life, n)
        self.ph = r.uniform(0, 1, n) * self.life
        self.size = r.uniform(*size, n)
        self.wa = r.uniform(*wob, n)
        self.wf = r.uniform(0.6, 2.2, n)
        self.rot = r.uniform(0, 6.283, n)
        self.depth = r.uniform(0.55, 1.45, n)
        self.idx = np.arange(n)

    def state(self, t, w, h):
        age_raw = t + self.ph
        cyc = np.floor(age_raw / self.life)
        age = age_raw - cyc * self.life
        jx = _frac(np.sin(cyc * 12.9898 + self.idx * 78.233) * 43758.5453)
        jy = _frac(np.sin(cyc * 39.346 + self.idx * 11.135) * 24634.6345)
        a = self.area
        x0 = a[0] + (a[2] - a[0]) * _frac(self.x0 + jx)
        y0 = a[1] + (a[3] - a[1]) * _frac(self.y0 + jy)
        x = x0 * w + self.vx * age * self.depth + self.wa * np.sin(self.wf * age + self.rot)
        y = y0 * h + self.vy * age * self.depth + 0.4 * self.wa * np.cos(self.wf * 1.3 * age + self.rot)
        u = age / self.life
        fade = np.sin(np.pi * u) ** 0.7
        return x, y, fade, u, age


def draw_embers(layer, p, t, color=(40, 150, 255), intensity=1.0, scale=1.0, frac=1.0):
    h, w = layer.shape[:2]
    x, y, fade, u, age = p.state(t, w, h)
    for i in range(int(p.n * frac)):
        f = fade[i] * intensity * (0.65 + 0.35 * math.sin(age[i] * 17 + p.rot[i] * 5))
        if f < 0.06:
            continue
        r = max(1, int(round(p.size[i] * p.depth[i] * scale)))
        col = (color[0] * f, color[1] * f, color[2] * f)
        cv2.circle(layer, (int(x[i]), int(y[i])), r, col, -1, cv2.LINE_AA)


def draw_specks(img, p, t, color=(25, 25, 30), alpha=0.55, scale=1.0):
    """Dark ash / dust drawn onto the image (not additive)."""
    h, w = img.shape[:2]
    x, y, fade, u, age = p.state(t, w, h)
    ov = img.copy()
    for i in range(p.n):
        if fade[i] < 0.08:
            continue
        r = max(1, int(round(p.size[i] * p.depth[i] * scale)))
        cv2.circle(ov, (int(x[i]), int(y[i])), r, color, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, img, 1 - alpha, 0, img)


def draw_leaves(img, p, t, palette=((30, 30, 175), (25, 25, 140), (40, 45, 200)), scale=1.0, kind="maple", alpha=0.95):
    h, w = img.shape[:2]
    x, y, fade, u, age = p.state(t, w, h)
    for i in range(p.n):
        if fade[i] < 0.1:
            continue
        R = p.size[i] * p.depth[i] * scale * 3.2
        a0 = p.rot[i] + age[i] * (1.5 + p.wf[i])
        flip = abs(math.cos(age[i] * p.wf[i] * 1.7 + p.rot[i]))
        col = palette[i % len(palette)]
        if kind == "maple":
            pts = []
            for k in range(10):
                rr = R * (1.0 if k % 2 == 0 else 0.42)
                a = a0 + k * math.pi / 5
                pts.append((x[i] + rr * math.cos(a), y[i] + rr * math.sin(a) * (0.35 + 0.65 * flip)))
            cv2.fillPoly(img, [np.array(pts, np.int32)], col, cv2.LINE_AA)
        else:  # petal
            cv2.ellipse(img, (int(x[i]), int(y[i])), (max(1, int(R * 0.9)), max(1, int(R * 0.45 * (0.4 + flip)))),
                        math.degrees(a0), 0, 360, col, -1, cv2.LINE_AA)


# ------------------------------------------------------------------ impacts / sparks / water
def sparks(layer, origin, t, t0, n=60, speed=(300, 1000), life=(0.25, 0.8), grav=900, color=(235, 245, 255),
           seed=0, width=2, cone=None, scale=1.0):
    age = t - t0
    if age < 0:
        return
    r = np.random.default_rng(seed)
    ang = r.uniform(0, 2 * math.pi, n) if cone is None else np.radians(r.uniform(cone[0] - cone[1], cone[0] + cone[1], n))
    sp = r.uniform(*speed, n) * scale
    L = r.uniform(*life, n)
    ox, oy = origin
    for i in range(n):
        if age > L[i]:
            continue
        vx, vy = math.cos(ang[i]) * sp[i], math.sin(ang[i]) * sp[i]
        f = 1 - age / L[i]
        x1, y1 = ox + vx * age, oy + vy * age + 0.5 * grav * age * age
        a2 = max(0, age - 0.035)
        x0, y0 = ox + vx * a2, oy + vy * a2 + 0.5 * grav * a2 * a2
        col = (color[0] * f, color[1] * f, color[2] * f)
        cv2.line(layer, (int(x0), int(y0)), (int(x1), int(y1)), col, width, cv2.LINE_AA)


def droplets(layer, origin, t, t0, n=40, speed=(200, 700), life=(0.5, 1.1), grav=1700, seed=0, spread=55,
             color=(235, 225, 215), scale=1.0, size=(1.5, 4.0), width=(250, 290)):
    age = t - t0
    if age < 0:
        return
    r = np.random.default_rng(seed)
    ang = np.radians(-90 + r.uniform(-spread, spread, n))
    sp = r.uniform(*speed, n) * scale
    L = r.uniform(*life, n)
    sz = r.uniform(*size, n) * scale
    ox, oy = origin
    for i in range(n):
        if age > L[i]:
            continue
        f = 1 - (age / L[i]) ** 2
        x = ox + math.cos(ang[i]) * sp[i] * age
        y = oy + math.sin(ang[i]) * sp[i] * age + 0.5 * grav * scale * age * age
        a2 = max(0, age - 0.03)
        xp = ox + math.cos(ang[i]) * sp[i] * a2
        yp = oy + math.sin(ang[i]) * sp[i] * a2 + 0.5 * grav * scale * a2 * a2
        col = (color[0] * f, color[1] * f, color[2] * f)
        cv2.line(layer, (int(xp), int(yp)), (int(x), int(y)), col, max(1, int(sz[i] * 0.6)), cv2.LINE_AA)
        cv2.circle(layer, (int(x), int(y)), max(1, int(sz[i])), col, -1, cv2.LINE_AA)


def shock_ring(layer, c, t, t0, dur=0.5, r0=10, r1=260, width=6, color=(255, 255, 255), squash=1.0):
    u = (t - t0) / dur
    if u < 0 or u > 1:
        return
    r = r0 + (r1 - r0) * (1 - (1 - u) ** 3)
    f = (1 - u) ** 1.5
    cv2.ellipse(layer, (int(c[0]), int(c[1])), (int(r), max(1, int(r * squash))), 0, 0, 360,
                (color[0] * f, color[1] * f, color[2] * f), max(1, int(width * (1 - u * 0.7))), cv2.LINE_AA)


def ripples(layer, c, t, t0, n=3, dur=1.8, rmax=(160, 34), color=(200, 205, 215), gap=0.22, width=2):
    for k in range(n):
        u = (t - t0 - k * gap) / dur
        if 0 <= u <= 1:
            f = (1 - u) ** 1.6 * 0.8
            cv2.ellipse(layer, (int(c[0]), int(c[1])), (max(1, int(rmax[0] * u)), max(1, int(rmax[1] * u))), 0, 0, 360,
                        (color[0] * f, color[1] * f, color[2] * f), width, cv2.LINE_AA)


def speed_lines(layer, c, t, t0, dur=0.5, n=46, r_in=0.18, r_out=1.2, seed=3, color=(235, 235, 245), hold_twos=True, scale=None):
    u = (t - t0) / dur
    if u < 0 or u > 1:
        return
    h, w = layer.shape[:2]
    k = int(t * 12) if hold_twos else int(t * 24)
    r = np.random.default_rng(seed + k)
    diag = math.hypot(w, h)
    f = (1 - u) ** 0.8
    for _ in range(n):
        a = r.uniform(0, 2 * math.pi)
        r0 = diag * r.uniform(r_in, r_in + 0.25)
        r1 = r0 + diag * r.uniform(0.15, 0.55)
        col = tuple(float(x * f * r.uniform(0.5, 1.0)) for x in color)
        cv2.line(layer, (int(c[0] + math.cos(a) * r0), int(c[1] + math.sin(a) * r0)),
                 (int(c[0] + math.cos(a) * r1), int(c[1] + math.sin(a) * r1)), col, int(r.integers(1, 4)), cv2.LINE_AA)


def flare(layer, p, size=60, color=(255, 255, 255), strength=1.0, rot=0.0):
    x, y = int(p[0]), int(p[1])
    col = tuple(float(c * strength) for c in color)
    for k in range(2):
        a = rot + k * math.pi / 2
        dx, dy = math.cos(a) * size, math.sin(a) * size
        cv2.line(layer, (int(x - dx), int(y - dy)), (int(x + dx), int(y + dy)), col, 2, cv2.LINE_AA)
    for k in range(2):
        a = rot + math.pi / 4 + k * math.pi / 2
        dx, dy = math.cos(a) * size * 0.45, math.sin(a) * size * 0.45
        cv2.line(layer, (int(x - dx), int(y - dy)), (int(x + dx), int(y + dy)), tuple(c * 0.6 for c in col), 1, cv2.LINE_AA)
    cv2.circle(layer, (x, y), max(2, int(size * 0.13)), col, -1, cv2.LINE_AA)


def radial_glow(img, c, r, color, k=1.0):
    """Additive gaussian glow patch."""
    h, w = img.shape[:2]
    x0, y0, x1, y1 = int(max(0, c[0] - r)), int(max(0, c[1] - r)), int(min(w, c[0] + r)), int(min(h, c[1] + r))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    e0 = math.exp(-1 / 0.35)
    g = np.clip((np.exp(-(((xx - c[0]) ** 2 + (yy - c[1]) ** 2) / (0.35 * r * r))) - e0) / (1 - e0), 0, 1)
    add = np.stack([g * color[0], g * color[1], g * color[2]], -1) * k
    roi = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = np.clip(roi.astype(np.float32) + add, 0, 255).astype(np.uint8)


def flash(img, t, t0, color=(255, 255, 255), strength=0.9, decay=0.14):
    if t < t0:
        return img
    f = strength * math.exp(-(t - t0) / decay)
    if f < 0.01:
        return img
    return cv2.add(img, (int(color[0] * f), int(color[1] * f), int(color[2] * f), 0))


# ------------------------------------------------------------------ glitch / interface
def glitch(img, f, amount=1.0, seed=0, protect=(), bands=10, rgb=7, scan=True, maxshift=0.09):
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed * 9973 + f)
    out = img.copy()
    for _ in range(int(bands * amount)):
        y = int(rng.integers(0, h))
        hh = int(rng.integers(2, max(3, h // 12)))
        dx = int(rng.integers(-1000, 1000) / 1000 * w * maxshift * amount)
        out[y:y + hh] = np.roll(img[y:y + hh], dx, axis=1)
    if rgb and amount > 0:
        d = int(rgb * amount)
        out[..., 2] = np.roll(out[..., 2], d, axis=1)
        out[..., 0] = np.roll(out[..., 0], -d, axis=1)
    if scan:
        out[::3] = (out[::3].astype(np.uint16) * 215 // 255).astype(np.uint8)
    for (x0, y0, x1, y1) in protect:
        out[y0:y1, x0:x1] = img[y0:y1, x0:x1]
    return out


# ------------------------------------------------------------------ fire / smoke
def fire_mask(img, exclude=(), minv=120, sat=105):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    m = (((h <= 30) | (h >= 172)) & (s >= sat) & (v >= minv)).astype(np.float32)
    ph, pw = m.shape
    for (u, vv, rr) in exclude:
        cv2.circle(m, (int(u * pw), int(vv * ph)), int(rr * pw), 0, -1)
    return cv2.GaussianBlur(m, (0, 0), 3)


def flame_tongues(layer, ctx, anchors, t, strength=1.0, hold=12.0):
    """Individually drawn flame shapes (teardrop beziers), animated on twos."""
    tt = math.floor(t * hold) / hold
    for i, (u, v, sc) in enumerate(anchors):
        x, y = ctx.map(u, v)
        z = ctx.zoom
        hgt = (60 + 70 * hash01(i, 1.3)) * sc * z * (0.75 + 0.25 * math.sin(tt * 9 + i * 1.7)) * strength
        wid = hgt * (0.28 + 0.1 * hash01(i, 5.1))
        sway = math.sin(tt * 5.5 + i * 2.1) * wid * 0.9
        for k, col in enumerate(((20, 60, 235), (30, 130, 255), (110, 215, 255))):
            kk = 1 - k * 0.28
            hh, ww = hgt * kk, wid * kk
            pts = []
            for j in range(11):
                s = j / 10
                px = x + sway * s * s - ww * math.sin(math.pi * s) * (1 - 0.15 * s)
                py = y - hh * s
                pts.append((px, py))
            for j in range(10, -1, -1):
                s = j / 10
                px = x + sway * s * s + ww * math.sin(math.pi * s) * (1 - 0.15 * s)
                py = y - hh * s
                pts.append((px, py))
            cv2.fillPoly(layer, [np.array(pts, np.int32)], col, cv2.LINE_AA)


def sample_points(w01, n, seed, thr=0.6):
    ys, xs = np.nonzero(w01 > thr)
    if len(xs) == 0:
        return []
    r = np.random.default_rng(seed)
    idx = r.choice(len(xs), min(n, len(xs)), replace=False)
    H_, W_ = w01.shape
    return [(xs[i] / W_, ys[i] / H_, 0.5 + r.random() * 0.9) for i in idx]


def smoke_overlay(view, noise, t, mask, color=(60, 55, 58), alpha=0.4, speed=(6, -18), thr=0.42, soft=0.3, scale=1.0):
    h, w = view.shape[:2]
    sw, sh = w // 2, h // 2
    n = noise.at(t * speed[0], t * speed[1], (noise.w, noise.h))
    n = cv2.resize(n, (sw, sh), interpolation=cv2.INTER_LINEAR) if (noise.w, noise.h) != (sw, sh) else n
    a = np.clip((n - thr) / soft, 0, 1) ** 1.2 * alpha
    if mask is not None:
        m = mask if mask.shape == a.shape else cv2.resize(mask, (sw, sh))
        a = a * m
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]
    col = np.array(color, np.float32)[None, None, :]
    return (view.astype(np.float32) * (1 - a) + col * a).astype(np.uint8)


# ------------------------------------------------------------------ sword trails (reveals the painted trail)
class Trail:
    """Detects the painted blade-trail in a plate, removes it (inpaint), and re-reveals it
    along the true sweep direction so the light follows the sword's motion."""

    def __init__(self, plate, mode="x", reverse=False, thr=165, min_area=700, region=None, grow=4, angle=None, cool=True):
        img = plate
        b, g, r = [c.astype(np.int16) for c in cv2.split(img)]
        mn = np.minimum(np.minimum(b, g), r)
        mask = ((mn > thr) & ((b >= r - 14) if cool else True)).astype(np.uint8)
        h, w = mask.shape
        if region:
            m2 = np.zeros_like(mask)
            m2[int(region[1] * h):int(region[3] * h), int(region[0] * w):int(region[2] * w)] = 1
            mask &= m2
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
        keep = [c for c in range(1, n) if st[c, 4] >= min_area]
        mask = np.isin(lab, keep).astype(np.uint8)
        self.mask = mask
        dil = cv2.dilate(mask, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
        small = cv2.resize(img, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
        sm = cv2.resize(dil, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST) * 255
        bg = cv2.inpaint(small, sm, 5, cv2.INPAINT_TELEA)
        self.bg = cv2.resize(bg, (w, h), interpolation=cv2.INTER_CUBIC)
        self.alpha = cv2.GaussianBlur(dil.astype(np.float32), (0, 0), 1.6)
        ys, xs = np.nonzero(mask)
        self.ok = len(xs) > 0
        if not self.ok:
            self.s = np.zeros((h, w), np.float32)
            self.bbox = (0, 0, 1, 1)
            return
        self.bbox = (max(0, xs.min() - 12), max(0, ys.min() - 12), min(w, xs.max() + 13), min(h, ys.max() + 13))
        X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        if mode == "x":
            s = (X - xs.min()) / max(1, xs.max() - xs.min())
        elif mode == "y":
            s = (Y - ys.min()) / max(1, ys.max() - ys.min())
        elif mode == "angle":
            a = math.radians(angle)
            pr = X * math.cos(a) + Y * math.sin(a)
            p = xs * math.cos(a) + ys * math.sin(a)
            s = (pr - p.min()) / max(1e-3, p.max() - p.min())
        else:  # circle fit
            A = np.c_[2 * xs, 2 * ys, np.ones(len(xs))].astype(np.float64)
            bb = (xs.astype(np.float64) ** 2 + ys.astype(np.float64) ** 2)
            sol = np.linalg.lstsq(A, bb, rcond=None)[0]
            self.cx, self.cy = sol[0], sol[1]
            self.R = math.sqrt(max(1.0, sol[2] + sol[0] ** 2 + sol[1] ** 2))
            th = np.arctan2(Y - self.cy, X - self.cx)
            tm = np.arctan2(ys - self.cy, xs - self.cx)
            mean = math.atan2(np.sin(tm).mean(), np.cos(tm).mean())
            rel = (th - mean + math.pi) % (2 * math.pi) - math.pi
            relm = (tm - mean + math.pi) % (2 * math.pi) - math.pi
            s = (rel - relm.min()) / max(1e-3, relm.max() - relm.min())
            self.arc = (mean, relm.min(), relm.max())
        s = np.clip(s, -0.5, 1.5).astype(np.float32)
        self.s = 1 - s if reverse else s
        # per-bin centroids of mask along s (for the glowing sword tip)
        sv = self.s[ys, xs]
        self.bins = []
        for k in range(48):
            sel = (sv >= k / 48) & (sv < (k + 1) / 48)
            self.bins.append((xs[sel].mean() / w, ys[sel].mean() / h) if sel.any() else None)
        self.w, self.h = w, h

    def apply(self, plate, head, tail=9.0, fade=1.0, feather=0.04):
        if not self.ok:
            return plate
        x0, y0, x1, y1 = self.bbox
        s = self.s[y0:y1, x0:x1]
        a = np.clip((head - s) / feather, 0, 1)
        if tail < 5:
            a *= np.clip(1 - (head - s - tail) / 0.3, 0, 1)
        a = a * self.alpha[y0:y1, x0:x1] * fade
        out = plate.copy()
        roi = blend_mask(self.bg[y0:y1, x0:x1], plate[y0:y1, x0:x1], a)
        out[y0:y1, x0:x1] = roi
        return out

    def tip(self, head):
        k = int(clamp(head, 0, 0.999) * 48)
        for d in range(48):
            for kk in (k - d, k + d):
                if 0 <= kk < 48 and self.bins[kk] is not None:
                    return self.bins[kk]
        return (0.5, 0.5)


# ------------------------------------------------------------------ eyes / tears / veins
def blink(plate, eye, closure, skin=None, lash=(28, 24, 38)):
    """Anime eyelid close on the plate. eye=(u,v,rx,ry,deg) in plate-normalised units (rx,ry of plate WIDTH)."""
    if closure <= 0.02:
        return plate
    h, w = plate.shape[:2]
    u, v, rx, ry, deg = eye
    cx, cy, a, b = u * w, v * h, rx * w * 1.18, ry * w * 1.25
    pad = int(max(a, b) * 1.6)
    x0, y0, x1, y1 = int(max(0, cx - pad)), int(max(0, cy - pad)), int(min(w, cx + pad)), int(min(h, cy + pad))
    roi = plate[y0:y1, x0:x1]
    if skin is None:
        sy, sx = int(max(0, cy - b * 1.9)), int(cx)
        skin = tuple(float(c) for c in plate[sy:sy + 6, max(0, sx - 3):sx + 3].reshape(-1, 3).mean(0))
    m = np.zeros(roi.shape[:2], np.uint8)
    cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(a), int(b)), deg, 0, 360, 255, -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:roi.shape[0], 0:roi.shape[1]].astype(np.float32)
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    xr = (xx - (cx - x0)) * ca + (yy - (cy - y0)) * sa
    yr = -(xx - (cx - x0)) * sa + (yy - (cy - y0)) * ca
    ylid = -b + closure * 2 * b + 0.28 * b * closure * (1 - np.clip(xr / a, -1, 1) ** 2)
    lid = (yr < ylid).astype(np.float32) * (m.astype(np.float32) / 255)
    lashband = np.exp(-((yr - ylid) / (0.16 * b + 1)) ** 2) * (m.astype(np.float32) / 255) * min(1.0, closure * 3)
    lid = cv2.GaussianBlur(lid, (0, 0), 1.2)
    lashband = cv2.GaussianBlur(lashband, (0, 0), 0.8)
    base = roi.astype(np.float32)
    sk = np.array(skin, np.float32)[None, None, :]
    base = base * (1 - lid[..., None]) + sk * lid[..., None]
    la = np.array(lash, np.float32)[None, None, :]
    base = base * (1 - lashband[..., None] * 0.95) + la * lashband[..., None] * 0.95
    out = plate.copy()
    out[y0:y1, x0:x1] = np.clip(base, 0, 255).astype(np.uint8)
    return out


def blink_curve(t, times, dur=0.22):
    c = 0.0
    for t0 in times:
        u = (t - t0) / dur
        if 0 <= u <= 1:
            c = max(c, math.sin(math.pi * u) ** 0.6)
    return c


def tear(view, ctx, path, t, t0, dur, size=1.0, trail=True, grow=0.5):
    u = (t - t0) / dur
    if u < 0 or u > 1.05:
        return
    pts = np.array([ctx.map(*p) for p in path], np.float32)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.r_[0, np.cumsum(seg)]
    # slow start (tear forms and clings), then runs down the cheek
    prog = 0.0 if u < grow * 0.35 else EASE["in"]((u - grow * 0.35) / (1 - grow * 0.35)) ** 0.8
    d = clamp(prog) * cum[-1]
    x = float(np.interp(d, cum, pts[:, 0]))
    y = float(np.interp(d, cum, pts[:, 1]))
    s = ctx.zoom * size
    form = smooth(0, grow * 0.5, u)
    fade = 1 - smooth(0.9, 1.05, u)
    if trail and d > 2:
        k = max(2, int(np.searchsorted(cum, d)))
        tr = np.zeros(view.shape[:2], np.uint8)
        cv2.polylines(tr, [np.vstack([pts[:k], [[x, y]]]).astype(np.int32)], False, 255, max(1, int(2 * s)), cv2.LINE_AA)
        tr = cv2.GaussianBlur(tr, (0, 0), 1.3).astype(np.float32) / 255 * 0.22 * fade
        view[:] = np.clip(view.astype(np.float32) + tr[..., None] * np.array([70, 80, 95], np.float32), 0, 255).astype(np.uint8)
    rx, ry = 3.4 * s * form, 5.6 * s * form
    if rx < 0.8:
        return
    r = int(max(rx, ry) * 2 + 4)
    x0, y0, x1, y1 = int(x - r), int(y - r), int(x + r), int(y + r)
    if x0 < 0 or y0 < 0 or x1 > view.shape[1] or y1 > view.shape[0]:
        return
    roi = view[y0:y1, x0:x1].astype(np.float32)
    m = np.zeros(roi.shape[:2], np.uint8)
    cv2.ellipse(m, (r, r), (int(rx), int(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 0.8).astype(np.float32) / 255 * fade
    lit = roi + np.array([55, 62, 78], np.float32)
    roi = roi * (1 - m[..., None] * 0.75) + lit * (m[..., None] * 0.75)
    hl = np.zeros(m.shape, np.uint8)
    cv2.circle(hl, (int(r - rx * 0.35), int(r - ry * 0.4)), max(1, int(rx * 0.38)), 255, -1, cv2.LINE_AA)
    hl = cv2.GaussianBlur(hl, (0, 0), 0.7).astype(np.float32) / 255 * fade
    roi = roi + hl[..., None] * 200
    rim = np.zeros(m.shape, np.uint8)
    cv2.ellipse(rim, (r, r + 1), (int(rx), int(ry)), 0, 20, 160, 255, 1, cv2.LINE_AA)
    rim = cv2.GaussianBlur(rim, (0, 0), 0.6).astype(np.float32) / 255 * fade
    roi = roi * (1 - rim[..., None] * 0.5)
    view[y0:y1, x0:x1] = np.clip(roi, 0, 255).astype(np.uint8)


class Veins:
    """Branching red energy that spreads across the face from the activated eye."""

    def __init__(self, origin, seed=1, n=16, length=0.22, bias=(0.0, 0.0), aspect=1.78):
        r = np.random.default_rng(seed)
        self.lines = []
        for i in range(n):
            a = r.uniform(0, 2 * math.pi)
            pts = [np.array(origin, float)]
            step = length / 22
            ang = a
            for k in range(22):
                ang += r.normal(0, 0.28)
                d = np.array([math.cos(ang), math.sin(ang)]) * step * (1 - 0.015 * k) + np.array(bias) * step
                pts.append(pts[-1] + d * np.array([1, aspect]))
            self.lines.append((np.array(pts), r.uniform(0.0, 0.35), 1.0))
            for j in (7, 13):
                if r.random() < 0.7:
                    a2 = ang + r.choice([-1, 1]) * r.uniform(0.6, 1.1)
                    sub = [pts[j].copy()]
                    for k in range(9):
                        a2 += r.normal(0, 0.3)
                        sub.append(sub[-1] + np.array([math.cos(a2), math.sin(a2)]) * step * 0.8 * np.array([1, aspect]))
                    self.lines.append((np.array(sub), r.uniform(0.2, 0.5), 0.55))

    def draw(self, layer, ctx, g, color=(30, 30, 255), width=2.0, pulse=1.0):
        for pts, delay, wmul in self.lines:
            gg = clamp((g - delay) / (1 - delay + 1e-6))
            n = int(len(pts) * gg)
            if n < 2:
                continue
            P = np.array([ctx.map(*p) for p in pts[:n + 1]], np.int32)
            for k in range(len(P) - 1):
                fall = 1 - k / len(pts)
                col = tuple(float(c * (0.35 + 0.65 * fall) * pulse) for c in color)
                cv2.line(layer, tuple(P[k]), tuple(P[k + 1]), col, max(1, int(width * wmul * (0.5 + fall) * ctx.zoom)), cv2.LINE_AA)
