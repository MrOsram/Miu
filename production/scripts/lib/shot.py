"""Shot framework: plate + deformation rig + camera + frame-space FX + grade."""
import os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from core import *
from fx import *

FONT_DIR = "/app/production/assets/fonts"


class Shot:
    def __init__(self, slug, dur, cam, rig=None, plate_fn=None, frame_fn=None, post=None, plate=None):
        self.P = plate or Plate.from_slug(slug)
        self.slug, self.dur = slug, dur
        self.frames = int(round(dur * FPS))
        self.cam, self.rig_fn, self.plate_fn, self.frame_fn, self.post = cam, rig, plate_fn, frame_fn, post
        self.rig = Rig(self.P.w, self.P.h) if rig else None
        self.base = self.P.img

    def render(self, f):
        t = f / FPS
        img = self.base
        if self.plate_fn:
            img = self.plate_fn(img, t, f)
        if self.rig_fn:
            self.rig.reset()
            self.rig_fn(self.rig, t)
            img = self.rig.apply(img)
        M = self.cam.matrix(self.P.w, self.P.h, self.P.rect, t)
        rw, rh = self.P.rect[2], self.P.rect[3]
        view = cv2.warpAffine(img, M, (rw, rh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ctx = Ctx(view, t, f, M, (self.P.w, self.P.h), self.P.rect)
        if self.frame_fn:
            r = self.frame_fn(ctx)
            if r is not None:
                view = r
        post = self.post(t) if callable(self.post) else (self.post or {})
        view = grade(view, seed=f, **post)
        return compose_frame(view, self.P.rect)


class Swirl:
    """Rotating / pulsing vortex deformation around a centre (rift clouds)."""

    def __init__(self, pw, ph, center, radius, q=4):
        self.pw, self.ph, self.q = pw, ph, q
        fw, fh = pw // q, ph // q
        v, u = np.mgrid[0:fh, 0:fw].astype(np.float32)
        self.X, self.Y = (u + 0.5) * q, (v + 0.5) * q
        self.cx, self.cy = center[0] * pw, center[1] * ph
        dx, dy = self.X - self.cx, self.Y - self.cy
        self.r = np.hypot(dx, dy)
        self.phi = np.arctan2(dy, dx)
        self.fall = np.exp(-(self.r / (radius * pw)) ** 2).astype(np.float32)
        bx, by = np.meshgrid(np.arange(pw, dtype=np.float32), np.arange(ph, dtype=np.float32))
        self.bx, self.by = bx, by

    def apply(self, img, t, deg_per_s=7.0, pulse=0.035, hz=0.35):
        ang = math.radians(deg_per_s * t) * self.fall
        rs = 1 + pulse * math.sin(2 * math.pi * hz * t) * self.fall
        r2 = self.r * rs
        mx = self.cx + r2 * np.cos(self.phi - ang)
        my = self.cy + r2 * np.sin(self.phi - ang)
        mx = cv2.resize(mx, (self.pw, self.ph), interpolation=cv2.INTER_LINEAR)
        my = cv2.resize(my, (self.pw, self.ph), interpolation=cv2.INTER_LINEAR)
        return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


_FA = {}


def persian_alpha(text, size, weight="Regular", pad=24):
    key = (text, size, weight)
    if key not in _FA:
        import arabic_reshaper
        from bidi.algorithm import get_display
        shaped = get_display(arabic_reshaper.reshape(text))
        font = ImageFont.truetype(f"{FONT_DIR}/Vazirmatn-{weight}.ttf", size)
        bb = font.getbbox(shaped)
        im = Image.new("L", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), shaped, font=font, fill=255)
        _FA[key] = np.asarray(im, np.float32) / 255
    return _FA[key]


def overlay_alpha(view, alpha, cx, cy, color=(238, 238, 244), opacity=1.0, shadow=True):
    h, w = view.shape[:2]
    ah, aw = alpha.shape
    x0, y0 = int(cx - aw / 2), int(cy - ah / 2)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(w, x0 + aw), min(h, y0 + ah)
    if x1c <= x0c or y1c <= y0c:
        return
    a = alpha[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)] * opacity
    roi = view[y0c:y1c, x0c:x1c].astype(np.float32)
    if shadow:
        sh = cv2.GaussianBlur(a, (0, 0), 5) * 0.85
        roi *= (1 - sh[..., None])
    roi = roi * (1 - a[..., None]) + np.array(color, np.float32) * a[..., None]
    view[y0c:y1c, x0c:x1c] = np.clip(roi, 0, 255).astype(np.uint8)


def find_bands(img, xr=(0.0, 1.0), yr=(0.0, 1.0), gap=7, minpix=3):
    """Bright-red UI text/icon bands inside a card image -> list of (x0,y0,x1,y1) px."""
    h, w = img.shape[:2]
    r = img[..., 2].astype(np.int16)
    g = img[..., 1].astype(np.int16)
    m = (r > 150) & (g < 125)
    xs0, xs1, ys0, ys1 = int(xr[0] * w), int(xr[1] * w), int(yr[0] * h), int(yr[1] * h)
    sub = m[ys0:ys1, xs0:xs1]
    rows = np.nonzero(sub.sum(1) >= minpix)[0]
    out = []
    if len(rows) == 0:
        return out
    start = prev = rows[0]
    for y in list(rows[1:]) + [10 ** 9]:
        if y - prev > gap:
            band = sub[start:prev + 1]
            cols = np.nonzero(band.sum(0) >= 1)[0]
            out.append((xs0 + int(cols.min()) - 6, ys0 + int(start) - 5, xs0 + int(cols.max()) + 7, ys0 + int(prev) + 6))
            start = y
        prev = y
    return out


def std_cam(dur, a, b, hand=0.8, shake=(), seed=1, ease="io"):
    """a,b = (cx, cy, zoom[, roll])"""
    ra = a[3] if len(a) > 3 else 0
    rb = b[3] if len(b) > 3 else 0
    return Camera([(0, a[0], a[1], a[2], ra, ease), (dur, b[0], b[1], b[2], rb)], shake=shake, hand=hand, seed=seed)


class RawPlate:
    """Plate wrapper for pre-built oversize stages / composites."""

    def __init__(self, img, rect=(0, 0, W, H)):
        self.img, self.rect = img, rect
        self.h, self.w = img.shape[:2]


def fire_glow_plate(img, fw, noise, t, amp=60, speed=(10, -40), col=(0.22, 0.55, 1.0)):
    """Additive flame flicker restricted to the fire mask (plate space)."""
    n = noise.at(t * speed[0], t * speed[1], (noise.w, noise.h))
    n = cv2.resize(n, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    add = fw * n * amp
    layer = cv2.merge([add * col[0], add * col[1], add * col[2]])
    return cv2.add(img, np.clip(layer, 0, 255).astype(np.uint8))


class FlowMorph:
    """Optical-flow guided in-betweens between two aligned key drawings (A -> B)."""

    def __init__(self, A, B):
        self.A, self.B = A, B
        h, w = A.shape[:2]
        ga = cv2.cvtColor(cv2.resize(A, (w // 2, h // 2)), cv2.COLOR_BGR2GRAY)
        gb = cv2.cvtColor(cv2.resize(B, (w // 2, h // 2)), cv2.COLOR_BGR2GRAY)
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        fab = dis.calc(ga, gb, None)
        fba = dis.calc(gb, ga, None)
        self.fab = cv2.resize(fab, (w, h)) * 2.0
        self.fba = cv2.resize(fba, (w, h)) * 2.0
        bx, by = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        self.bx, self.by = bx, by

    def at(self, t):
        t = clamp(t)
        if t <= 0:
            return self.A
        if t >= 1:
            return self.B
        a = cv2.remap(self.A, self.bx - t * self.fab[..., 0], self.by - t * self.fab[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        b = cv2.remap(self.B, self.bx - (1 - t) * self.fba[..., 0], self.by - (1 - t) * self.fba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return cv2.addWeighted(a, 1 - t, b, t, 0)
