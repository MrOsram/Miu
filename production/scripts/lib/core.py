"""Core toolkit for the 2D production pipeline.

Geometry / camera / grading / displacement-field rig (2D deformation rig) / noise.
All animation is a pure function of time `t` (seconds) so any frame can be
rendered independently and in parallel (deterministic, reproducible).
"""
import os, math
import numpy as np, cv2

cv2.setNumThreads(1)
W, H, FPS = 1920, 1080, 24
WORK = os.environ.get("PROD_WORK", "/tmp/work")
PNG = os.path.join(WORK, "png")


# ------------------------------------------------------------------ maths
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    if b == a:
        return float(x >= b)
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


EASE = {
    "lin": lambda t: t,
    "io": lambda t: t * t * (3 - 2 * t),
    "in": lambda t: t * t * t,
    "out": lambda t: 1 - (1 - t) ** 3,
    "iop": lambda t: t * t * t * (t * (6 * t - 15) + 10),
}


def hash01(*a):
    h = 0.0
    for i, v in enumerate(a):
        h += math.sin(v * 12.9898 + (i + 1) * 78.233) * 43758.5453
    return h - math.floor(h)


# ------------------------------------------------------------------ images
def png_path(slug):
    for f in sorted(os.listdir(PNG)):
        if f.endswith("-" + slug + ".png") or f == slug + ".png":
            return os.path.join(PNG, f)
    raise FileNotFoundError(slug)


_IMG = {}


def load(slug, trim=3):
    key = (slug, trim)
    if key not in _IMG:
        im = cv2.imread(png_path(slug))
        h, w = im.shape[:2]
        t = trim if min(h, w) > 600 else 1
        if t:
            im = im[t:h - t, t:w - t]
        _IMG[key] = im
    return _IMG[key]


class Plate:
    """Source artwork resampled to master resolution + its frame rectangle.
    Wide images are letterboxed (never cropped); near-16:9 images fill the frame."""

    def __init__(self, img, letterbox_above=1.86):
        h, w = img.shape[:2]
        asp = w / h
        self.src_size = (w, h)
        rw = W
        rh = H if asp <= letterbox_above else int(round(W / asp / 2) * 2)
        s = max(rw / w, rh / h)  # cover
        interp = cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA
        self.img = cv2.resize(img, (rw, int(round(h * s))), interpolation=interp)
        self.h, self.w = self.img.shape[:2]
        self.rect = (0, (H - rh) // 2, rw, rh)

    @classmethod
    def from_slug(cls, slug, **kw):
        return cls(load(slug), **kw)


# ------------------------------------------------------------------ camera
class Camera:
    """Keyframed virtual camera. keys: (t, cx, cy, zoom, roll_deg[, ease])."""

    def __init__(self, keys, shake=(), hand=0.0, seed=1):
        self.keys = [(k[0], k[1], k[2], k[3], k[4] if len(k) > 4 else 0.0,
                      k[5] if len(k) > 5 else "io") for k in keys]
        self.shake = list(shake)  # (t0, dur, amp_px, hz)
        self.hand = hand
        self.seed = seed

    def state(self, t):
        k = self.keys
        if t <= k[0][0]:
            return k[0][1:5]
        for a, b in zip(k[:-1], k[1:]):
            if t <= b[0]:
                u = EASE[a[5]]((t - a[0]) / max(1e-6, b[0] - a[0]))
                return tuple(lerp(a[i], b[i], u) for i in (1, 2, 3, 4))
        return k[-1][1:5]

    def offset(self, t):
        ox = oy = 0.0
        if self.hand:
            s = self.seed
            ox += self.hand * (math.sin(t * 1.7 + s) + 0.5 * math.sin(t * 3.1 + 2 * s))
            oy += self.hand * (math.sin(t * 1.3 + 3 * s) + 0.5 * math.sin(t * 2.7 + s))
        for (t0, dur, amp, hz) in self.shake:
            if t0 <= t < t0 + dur:
                d = 1 - (t - t0) / dur
                ph = (t - t0) * hz * 2 * math.pi
                ox += amp * d * math.sin(ph * 1.0 + 0.4)
                oy += amp * d * math.cos(ph * 1.37 + 1.1)
        return ox, oy

    def matrix(self, pw, ph, rect, t):
        cx, cy, z, rot = self.state(t)
        rw, rh = rect[2], rect[3]
        s = z * max(rw / pw, rh / ph)
        vw, vh = rw / s, rh / s
        px = clamp(cx * pw, vw / 2, pw - vw / 2) if vw < pw else pw / 2
        py = clamp(cy * ph, vh / 2, ph - vh / 2) if vh < ph else ph / 2
        M = cv2.getRotationMatrix2D((px, py), -rot, s)
        ox, oy = self.offset(t)
        M[0, 2] += rw / 2 - px + ox
        M[1, 2] += rh / 2 - py + oy
        return M


# ------------------------------------------------------------------ noise
class Noise:
    """Tileable fBm texture, scrollable with sub-pixel offsets."""

    def __init__(self, h, w, seed=0, cells=6, octaves=4, gain=0.55):
        rng = np.random.default_rng(seed)
        tex = np.zeros((h, w), np.float32)
        amp, tot = 1.0, 0.0
        c = cells
        for _ in range(octaves):
            g = rng.random((c, c)).astype(np.float32)
            big = cv2.resize(np.tile(g, (3, 3)), (3 * w, 3 * h), interpolation=cv2.INTER_CUBIC)
            tex += amp * big[h:2 * h, w:2 * w]
            tot += amp
            amp *= gain
            c *= 2
        tex /= tot
        tex = (tex - tex.min()) / (tex.max() - tex.min() + 1e-6)
        self.tex, self.h, self.w = tex, h, w

    def at(self, ox=0.0, oy=0.0, out=None):
        M = np.float32([[1, 0, -ox], [0, 1, -oy]])
        o = out or (self.w, self.h)
        return cv2.warpAffine(self.tex, M, o, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


# ------------------------------------------------------------------ deformation rig
class Rig:
    """Displacement-field based 2D rig (breathing, cloth/hair sway, local
    rotations, heat haze). Fields live at 1/4 plate resolution."""

    def __init__(self, pw, ph, q=4):
        self.pw, self.ph, self.q = pw, ph, q
        self.fw, self.fh = pw // q, ph // q
        v, u = np.mgrid[0:self.fh, 0:self.fw].astype(np.float32)
        self.U = (u + 0.5) / self.fw
        self.V = (v + 0.5) / self.fh
        bx, by = np.meshgrid(np.arange(pw, dtype=np.float32), np.arange(ph, dtype=np.float32))
        self.bx, self.by = bx, by
        self.reset()

    def reset(self):
        self.dx = np.zeros((self.fh, self.fw), np.float32)
        self.dy = np.zeros((self.fh, self.fw), np.float32)
        self.used = False

    # weight maps ---------------------------------------------------------
    def blob(self, u, v, rx, ry, power=1.0):
        d = ((self.U - u) / rx) ** 2 + ((self.V - v) / ry) ** 2
        return np.exp(-d * power).astype(np.float32)

    def poly(self, pts, blur=0.01):
        m = np.zeros((self.fh, self.fw), np.uint8)
        p = np.array([[x * self.fw, y * self.fh] for x, y in pts], np.int32)
        cv2.fillPoly(m, [p], 255)
        k = max(1, int(blur * self.fw) | 1)
        return cv2.GaussianBlur(m.astype(np.float32) / 255, (k, k), 0)

    # displacement ops ('content moves by d') ---------------------------
    def shift(self, w, dx=0.0, dy=0.0):
        self.dx += w * dx
        self.dy += w * dy
        self.used = True

    def wave(self, w, ax=0.0, ay=0.0, ky=3.0, kx=0.0, t=0.0, speed=1.0, phase=0.0, grad=None):
        ph = 2 * math.pi * (ky * self.V + kx * self.U - t * speed) + phase
        s = np.sin(ph).astype(np.float32)
        ww = w if grad is None else w * grad
        self.dx += ww * ax * s
        self.dy += ww * ay * s
        self.used = True

    def rotate(self, w, pivot, deg):
        a = math.radians(deg)
        px = (self.U - pivot[0]) * self.pw
        py = (self.V - pivot[1]) * self.ph
        c, s = math.cos(a), math.sin(a)
        self.dx += w * (c * px - s * py - px)
        self.dy += w * (s * px + c * py - py)
        self.used = True

    def scale(self, w, center, f):
        self.dx += w * (f - 1) * (self.U - center[0]) * self.pw
        self.dy += w * (f - 1) * (self.V - center[1]) * self.ph
        self.used = True

    def haze(self, w, noise, amp, t, speed=(6.0, -9.0)):
        n1 = noise.at(t * speed[0], t * speed[1], (self.fw, self.fh))
        n2 = noise.at(-t * speed[1] * 0.7 + 31, t * speed[0] * 0.8 + 17, (self.fw, self.fh))
        self.dx += w * amp * (n1 - 0.5) * 2
        self.dy += w * amp * (n2 - 0.5) * 2
        self.used = True

    def ripple(self, w, amp, t, k=40.0, speed=1.6, depth_gain=True):
        g = (0.3 + 1.2 * (self.V - self.V.min())) if depth_gain else 1.0
        self.dx += w * amp * g * np.sin(2 * math.pi * (k * self.V - t * speed) + 7 * self.U)
        self.dy += w * amp * 0.25 * np.sin(2 * math.pi * (k * 0.6 * self.V + 5 * self.U - t * speed * 0.8))
        self.used = True

    def lum_weight(self, img, lo=0.2, hi=0.5, blur=1.5):
        g = cv2.cvtColor(cv2.resize(img, (self.fw, self.fh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        w = np.clip((g.astype(np.float32) / 255 - lo) / (hi - lo), 0, 1)
        return cv2.GaussianBlur(w, (0, 0), blur)

    def apply(self, img):
        if not self.used:
            return img
        dx = cv2.resize(self.dx, (self.pw, self.ph), interpolation=cv2.INTER_LINEAR)
        dy = cv2.resize(self.dy, (self.pw, self.ph), interpolation=cv2.INTER_LINEAR)
        return cv2.remap(img, self.bx - dx, self.by - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ------------------------------------------------------------------ grading / post
def _lut(gain, gamma, lift):
    x = np.arange(256, dtype=np.float32) / 255
    out = np.clip(lift + (x ** (1 / gamma)) * gain, 0, 1)
    return (out * 255).astype(np.uint8)


_VIG = {}


def vignette_mask(w, h, strength):
    key = (w, h, round(strength, 2))
    if key not in _VIG:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
        m = 1 - strength * np.clip(d - 0.45, 0, 1) ** 1.6
        m = np.clip(m, 0, 1)
        _VIG[key] = cv2.cvtColor((m * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    return _VIG[key]


def grade(img, gain=(1, 1, 1), gamma=1.0, lift=(0, 0, 0), sat=1.0, bloom=0.0, bloom_thr=170,
          vig=0.0, grain=0.0, seed=0, exposure=1.0):
    """gain/lift are BGR triples. Order: LUT -> saturation -> bloom -> vignette -> grain."""
    chans = cv2.split(img)
    out = [cv2.LUT(c, _lut(min(3.0, g * exposure), gamma, l)) for c, g, l in zip(chans, gain, lift)]
    img = cv2.merge(out)
    if abs(sat - 1) > 0.01:
        gr = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        g3 = cv2.cvtColor(gr, cv2.COLOR_GRAY2BGR)
        img = cv2.addWeighted(img, sat, g3, 1 - sat, 0)
    if bloom > 0:
        h, w = img.shape[:2]
        sm = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
        sm = cv2.subtract(sm, (bloom_thr, bloom_thr, bloom_thr, 0))
        sm = cv2.convertScaleAbs(sm, alpha=255.0 / max(1, 255 - bloom_thr))
        sm = cv2.GaussianBlur(sm, (0, 0), 7)
        big = cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
        img = cv2.addWeighted(img, 1.0, big, bloom, 0)
    if vig > 0:
        h, w = img.shape[:2]
        img = cv2.multiply(img, vignette_mask(w, h, vig), scale=1 / 255)
    if grain > 0:
        h, w = img.shape[:2]
        rng = np.random.default_rng(seed)
        n = rng.normal(0, grain, (h // 2, w // 2)).astype(np.float32)
        n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
        pos = cv2.cvtColor(np.clip(n, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        neg = cv2.cvtColor(np.clip(-n, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        img = cv2.subtract(cv2.add(img, pos), neg)
    return img


def add_glow(img, layer, strength=1.0, blur=9, keep_core=0.6):
    """Additive composite of an emissive layer with soft halo."""
    if layer is None:
        return img
    h, w = img.shape[:2]
    sm = cv2.resize(layer, (w // 3, h // 3), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), blur / 3)
    halo = cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
    img = cv2.add(img, cv2.convertScaleAbs(halo, alpha=strength))
    return cv2.add(img, cv2.convertScaleAbs(layer, alpha=keep_core * strength))


def blend_mask(base, over, mask01):
    """base*(1-m)+over*m, mask float32 (h,w) 0..1."""
    m = mask01[..., None]
    return (base.astype(np.float32) * (1 - m) + over.astype(np.float32) * m).astype(np.uint8)


def compose_frame(view, rect):
    canvas = np.zeros((H, W, 3), np.uint8)
    x0, y0, rw, rh = rect
    canvas[y0:y0 + rh, x0:x0 + rw] = view
    return canvas


class Ctx:
    """Per-frame context handed to frame-space effect callbacks."""

    def __init__(self, view, t, f, M, plate_size, rect):
        self.view, self.t, self.f, self.M = view, t, f, M
        self.pw, self.ph = plate_size
        self.rect = rect
        self.h, self.w = view.shape[:2]
        self.zoom = float(math.sqrt(abs(M[0, 0] ** 2 + M[0, 1] ** 2)))

    def map(self, u, v):
        x, y = u * self.pw, v * self.ph
        return (self.M[0, 0] * x + self.M[0, 1] * y + self.M[0, 2],
                self.M[1, 0] * x + self.M[1, 1] * y + self.M[1, 2])
