"""S12 — Samurai chase sequence, built from the 22 REAL key poses extracted from the sheet.

Pipeline: extracted silhouette sprites -> pose-to-pose timing (holds + in-between transitions)
-> flow-guided morph of the drawings between key poses (animation on twos, ones for fast moves)
-> root motion + camera follow -> tip-tracked sword trail -> impact / landing effects.
The stage background is the sheet's own golden backdrop (figures inpainted out, sky extended)."""
import sys, os, json, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from shot import *
from shots_rift import band_mask

PD = "/app/production/assets/characters/ronin_poses"
S = 2.0                      # sheet px -> stage px
CW, CH, AX, AY = 640, 320, 240, 300
SKY = 546                    # height of the synthesised sky above the sheet band
INTRO = 3.6

HOLD = [1.2, .7, .35, .3, .45, .25, .2, .3, .2, .5, .15, .15, .3, .4, .3, .2, .15, .2, .3, .15, .5, 1.8]
TRANS = [.5, .4, .25, .3, .3, .25, .2, .3, .3, .25, .15, .2, .3, .25, .4, .2, .2, .25, .3, .25, .35]
ROOT = [760, 770, 790, 830, 850, 920, 990, 1020, 1100, 1110, 1240, 1300, 1310, 1310, 1350, 1520, 1650, 1800, 1830, 1960, 1990, 1990]
TIPMODE = {2: "R", 3: "R", 4: "T", 5: "R", 6: "T", 10: "R", 11: "R", 12: "L", 13: "R", 15: "R", 16: "R", 17: "R", 18: "T"}
TRAILW = {3: .7, 4: 1, 5: 1, 6: 1, 7: .5, 10: 1, 11: 1, 12: .8, 15: .9, 16: 1, 17: 1, 18: 1}
ZOOM = [(0, 1.45), (2.2, 1.45), (3.4, 1.7), (5.2, 1.85), (6.4, 1.6), (8.2, 1.9), (9.4, 1.55), (11.6, 1.5), (14.0, 1.45), (30, 1.4)]
PHASES = {0: "آماده‌سازی", 1: "انتقال وزن", 13: "حرکت دست به‌سوی شمشیر", 3: "کشیدن شمشیر", 9: "پیش‌حرکت حمله", 8: "شتاب رو‌به‌جلو",
          17: "مسیر شمشیر و برخورد", 12: "واکنش بدن", 15: "ادامه حرکت", 18: "جهش", 19: "چرخش هوایی", 20: "فرود و بازیابی", 21: "ژست نهایی"}


def build_stage():
    cache = os.path.join(WORK, "chase_stage.png")
    if os.path.exists(cache):
        return cv2.imread(cache)
    meta = json.load(open(PD + "/poses.json"))
    sheet = load("06-samurai-chase-sequence", trim=0)
    b0, b1 = meta["bands"][1]
    y0, y1 = b0, 579
    band = sheet[y0:y1].copy()
    mask = np.zeros(band.shape[:2], np.uint8)
    for m in meta["poses"]:
        if m["row"] != 2:
            continue
        sp = cv2.imread(f"{PD}/pose_{m['index']:02d}.png", cv2.IMREAD_UNCHANGED)
        x0, yy0, x1, yy1 = m["sheet_bbox"]
        a = (sp[..., 3] > 30).astype(np.uint8) * 255
        ys = yy0 - y0
        hh, ww = a.shape
        mask[max(0, ys):ys + hh, x0:x0 + ww] |= a[max(0, -ys):, :min(ww, band.shape[1] - x0)][:band.shape[0] - max(0, ys)]
    mask = cv2.dilate(mask, np.ones((11, 11), np.uint8))
    mask[b1 - y0:, :] = 0
    clean = cv2.inpaint(band, mask, 7, cv2.INPAINT_TELEA)
    up = cv2.resize(clean, (3200, clean.shape[0] * 2), interpolation=cv2.INTER_CUBIC)
    top = up[0:6].astype(np.float32).mean(0)
    lum = top.mean(1)
    bright = lum > np.median(lum) + 40
    xs = np.arange(3200)
    for c in range(3):
        top[:, c] = np.interp(xs, xs[~bright], top[~bright, c])
    top[:700] = top[700:760].mean(0)   # drop the red maple leaves from the sky colour
    top = cv2.GaussianBlur(top[None], (0, 0), 60)[0]
    dark = top * 0.40
    ys_ = np.linspace(0, 1, SKY, dtype=np.float32)[:, None, None] ** 0.75
    ext = dark[None] * (1 - ys_) + top[None] * ys_
    n = cv2.resize(Noise(135, 400, seed=21, cells=4).tex, (3200, SKY))
    ext *= (0.88 + 0.24 * n)[..., None]
    ramp = np.linspace(0, 1, 24, dtype=np.float32)[None, :, None] if False else np.linspace(0, 1, 24, dtype=np.float32)[:, None, None]
    up = up.astype(np.float32)
    up[:24] = ext[-1][None] * (1 - ramp) + up[:24] * ramp
    stage = np.vstack([ext, up]).clip(0, 255).astype(np.uint8)
    # procedural grass line hides the inpainted foot areas
    gy = SKY + (557 - 312) * 2
    rng = np.random.default_rng(11)
    pts = [(0, gy + 60)]
    x = 0
    while x < 3200:
        hh = int(6 + 22 * rng.random() ** 2.2)
        pts += [(x, gy - 2), (x + 2, gy - hh), (x + 5, gy - 2)]
        x += int(rng.integers(4, 9))
    pts += [(3200, gy + 60)]
    cv2.fillPoly(stage, [np.array(pts, np.int32)], (14, 11, 17), cv2.LINE_AA)
    cv2.imwrite(cache, stage)
    return stage


class Poses:
    def __init__(self):
        meta = json.load(open(PD + "/poses.json"))
        self.meta = meta["poses"]
        self.alpha, self.tips, self.rootgap = [], [], []
        for m in self.meta:
            sp = cv2.imread(f"{PD}/pose_{m['index']:02d}.png", cv2.IMREAD_UNCHANGED)
            a = sp[..., 3].astype(np.float32) / 255
            h, w = a.shape
            gap = max(0, meta["bands"][m["row"] - 1][1] - m["sheet_bbox"][3])
            ox, oy = int(round(AX - m["foot"][0])), int(round(AY - gap - h))
            can = np.zeros((CH, CW), np.float32)
            sx0, sy0 = max(0, -ox), max(0, -oy)
            dx0, dy0 = max(0, ox), max(0, oy)
            ww, hh = min(w - sx0, CW - dx0), min(h - sy0, CH - dy0)
            can[dy0:dy0 + hh, dx0:dx0 + ww] = a[sy0:sy0 + hh, sx0:sx0 + ww]
            self.alpha.append(can)
            tp = {"R": m["tip_right"], "T": m["tip_top"], "L": m["tip_left"]}
            self.tips.append({k: (ox + v[0], oy + v[1]) for k, v in tp.items()})
        self.flow = {}
        yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
        self.bx, self.by = xx, yy

    def _flows(self, i, j):
        if (i, j) not in self.flow:
            ga = (cv2.GaussianBlur(self.alpha[i], (0, 0), 2.0) * 255).astype(np.uint8)
            gb = (cv2.GaussianBlur(self.alpha[j], (0, 0), 2.0) * 255).astype(np.uint8)
            dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
            self.flow[(i, j)] = (dis.calc(ga, gb, None), dis.calc(gb, ga, None))
        return self.flow[(i, j)]

    def morph(self, i, j, t):
        fab, fba = self._flows(i, j)
        a = cv2.remap(self.alpha[i], self.bx - t * fab[..., 0], self.by - t * fab[..., 1], cv2.INTER_LINEAR)
        b = cv2.remap(self.alpha[j], self.bx - (1 - t) * fba[..., 0], self.by - (1 - t) * fba[..., 1], cv2.INTER_LINEAR)
        m = (1 - t) * a + t * b
        return np.clip((m - 0.25) / 0.40, 0, 1)

    def tip(self, i, j, t):
        ti = self.tips[i][TIPMODE.get(i, "R")]
        tj = self.tips[j][TIPMODE.get(j, "R")]
        return (lerp(ti[0], tj[0], t), lerp(ti[1], tj[1], t))


def timeline():
    segs, t = [], 0.0
    for i in range(22):
        segs.append((t, t + HOLD[i], "hold", i))
        t += HOLD[i]
        if i < 21:
            segs.append((t, t + TRANS[i], "trans", i))
            t += TRANS[i]
    return segs, t


def smooth_zoom(tc):
    for (t0, z0), (t1, z1) in zip(ZOOM[:-1], ZOOM[1:]):
        if tc <= t1:
            return lerp(z0, z1, EASE["io"](clamp((tc - t0) / (t1 - t0))))
    return ZOOM[-1][1]


def build(dur):
    stage = build_stage()
    SW, SH = stage.shape[1], stage.shape[0]
    YG = SKY + (557 - 312) * 2          # ground line (feet) in stage px
    P0 = Plate.from_slug("06-samurai-chase-sequence")
    poses = Poses()
    segs, total = timeline()
    meta = json.load(open(PD + "/poses.json"))
    bands = [(b[0] / 900 * P0.h, b[1] / 900 * P0.h) for b in meta["bands"]]
    mist = Noise(270, 480, seed=31, cells=4)
    mmask = band_mask(H, W, 0.45, 0.95)
    leaves = Drift(22, 41, area=(0, 0, 1, 0.6), vx=(-40, 60), vy=(20, 60), life=(4, 8), size=(1.4, 3.0), wob=(10, 30))
    dust = Drift(60, 42, area=(0, 0.2, 1, 1), vx=(5, 25), vy=(-10, 2), life=(4, 8), size=(0.8, 1.7))
    seg_start = {s[3]: s[0] for s in segs if s[2] == "hold"}
    T_IMPACT = seg_start[17]
    T_LAND = seg_start[20]

    def locate(tc):
        tc = clamp(tc, 0, total - 1e-4)
        for s in segs:
            if tc < s[1]:
                return s
        return segs[-1]

    def state(tc):
        """-> (alpha canvas or None, root_x, tip_local, trail_w, phase_id)"""
        s = locate(tc)
        t0, t1, kind, i = s
        if kind == "hold":
            return i, i, 0.0, ROOT[i], TRAILW.get(i, 0) * 0.5
        u = EASE["io"]((tc - t0) / (t1 - t0))
        return i, i + 1, u, lerp(ROOT[i], ROOT[i + 1], u), lerp(TRAILW.get(i, 0), TRAILW.get(i + 1, 0), u)

    def tip_world(tc):
        i, j, u, rx, tw = state(tc)
        tl = poses.tip(i, j, u)
        return (rx + (tl[0] - AX) * S, YG + (tl[1] - AY) * S), tw

    def alpha_at(f, tc):
        s = locate(tc)
        fast = s[2] == "trans" and (s[1] - s[0]) <= 0.28
        tq = tc if fast else (f - f % 2) / FPS - INTRO
        tq = clamp(tq, 0, total - 1e-4)
        i, j, u, rx, tw = state(tq)
        a = poses.alpha[i] if j == i else poses.morph(i, j, u)
        # secondary motion: breathing + cloth flutter (hold frames only)
        if j == i:
            yy, xx = poses.by, poses.bx
            up = np.clip((AY - yy) / 220.0, 0, 1)
            fl = 1.3 * np.sin(2 * math.pi * 1.1 * tq + yy * 0.07) * up ** 1.3
            br = 1 + 0.012 * math.sin(2 * math.pi * tq / 2.4) if i in (0, 1, 13, 21) else 1.0
            a = cv2.remap(a, xx - fl, AY + (yy - AY) / br, cv2.INTER_LINEAR)
        return a, rx

    def render_stage_view(f, t, tc):
        a, rx = alpha_at(f, tc)
        z = smooth_zoom(tc)
        rxl = state(clamp(tc - 0.12, 0, total - 1e-4))[3]
        s_ = z
        vw, vh = W / s_, H / s_
        px = clamp(rxl + 300 / z * 0.8, vw / 2, SW - vw / 2)
        py = clamp(YG - 0.36 * vh, vh / 2, SH - vh / 2)
        shk = [(T_IMPACT, 0.45, 9, 15), (T_LAND, 0.4, 6, 12)]
        ox = oy = 0.0
        for (t0, d, amp, hz) in shk:
            if t0 <= tc < t0 + d:
                k = 1 - (tc - t0) / d
                ox += amp * k * math.sin((tc - t0) * hz * 6.28)
                oy += amp * k * math.cos((tc - t0) * hz * 8.1)
        M = np.float32([[s_, 0, W / 2 - s_ * px + ox], [0, s_, H / 2 - s_ * py + oy]])
        view = cv2.warpAffine(stage, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ctx = Ctx(view, t, f, M, (SW, SH), (0, 0, W, H))
        view = smoke_overlay(view, mist, t, mmask, color=(150, 190, 215), alpha=0.14, speed=(14, -2), thr=0.42)
        # silhouette (crisp, re-sampled from the drawing at final scale)
        ys, xs = np.nonzero(a > 0.02)
        if len(xs):
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            k = S * z
            crop = a[y0:y1, x0:x1]
            big = cv2.resize(crop, (max(2, int((x1 - x0) * k)), max(2, int((y1 - y0) * k))), interpolation=cv2.INTER_CUBIC)
            big = np.clip((big - 0.36) / 0.28, 0, 1)
            vx = M[0, 0] * rx + M[0, 2]
            vy = M[1, 1] * YG + M[1, 2]
            tlx, tly = int(vx + (x0 - AX) * k), int(vy + (y0 - AY) * k)
            bx0, by0 = max(0, tlx), max(0, tly)
            bx1, by1 = min(W, tlx + big.shape[1]), min(H, tly + big.shape[0])
            if bx1 > bx0 and by1 > by0:
                sub = big[by0 - tly:by1 - tly, bx0 - tlx:bx1 - tlx, None]
                roi = view[by0:by1, bx0:bx1].astype(np.float32)
                view[by0:by1, bx0:bx1] = (roi * (1 - sub) + np.array((10, 9, 13), np.float32) * sub).astype(np.uint8)
        lay = np.zeros_like(view)
        # tip-tracked sword trail (follows the real motion of the drawn sword)
        pts, ws = [], []
        for kk in range(0, 9):
            (wx, wy), tw = tip_world(max(0, tc - kk / FPS))
            pts.append((M[0, 0] * wx + M[0, 2], M[1, 1] * wy + M[1, 2]))
            ws.append(tw)
        if ws[0] > 0.05:
            for kk in range(len(pts) - 1):
                f_ = (1 - kk / len(pts)) ** 1.4 * min(ws[kk], ws[kk + 1])
                cv2.line(lay, (int(pts[kk][0]), int(pts[kk][1])), (int(pts[kk + 1][0]), int(pts[kk + 1][1])),
                         (255 * f_, 245 * f_, 225 * f_), max(1, int(9 * f_ * z / 1.6)), cv2.LINE_AA)
        # impact: blade contact
        (iw, _), _t = tip_world(T_IMPACT + 0.02)
        ix, iy = M[0, 0] * iw + M[0, 2], M[1, 1] * tip_world(T_IMPACT + 0.02)[0][1] + M[1, 2]
        sparks(lay, (ix, iy), tc, T_IMPACT, n=70, speed=(300, 1100), life=(0.2, 0.6), grav=800, color=(235, 245, 255), seed=5, width=2)
        shock_ring(lay, (ix, iy), tc, T_IMPACT, 0.45, 8, 230 * z / 1.6, 5)
        if 0 <= tc - T_IMPACT < 0.12:
            flare(lay, (ix, iy), 140 * z / 1.6, (255, 255, 255), 1.0, 0.3)
        # landing dust
        lx = M[0, 0] * ROOT[20] + M[0, 2]
        ly = M[1, 1] * YG + M[1, 2]
        du = (tc - T_LAND) / 0.9
        if 0 <= du <= 1:
            ov = np.zeros(view.shape[:2], np.float32)
            for q in range(9):
                ang = math.pi * (0.1 + 0.8 * q / 8) + math.pi
                r_ = 40 * z * du * (0.7 + 0.5 * hash01(q, 2.0))
                cx_, cy_ = lx + math.cos(ang) * 130 * z * du, ly + math.sin(ang) * 40 * z * du - 20 * z * du
                cv2.circle(ov, (int(cx_), int(cy_)), int(18 * z + r_), 1.0, -1, cv2.LINE_AA)
            ov = cv2.GaussianBlur(ov, (0, 0), 14 * z) * 0.45 * (1 - du)
            view = blend_mask(view, np.full_like(view, (130, 175, 205)), ov)
        mx, my = M[0, 0] * 2275 + M[0, 2], M[1, 1] * 790 + M[1, 2]
        radial_glow(view, (mx, my), 420 * z, (90, 150, 200), 0.18 + 0.05 * math.sin(t * 1.4))
        draw_leaves(view, leaves, t, scale=z * 0.9)
        draw_embers(lay, dust, t, color=(120, 170, 205), intensity=0.5, scale=z * 0.8)
        view = add_glow(view, lay, 0.9, 7)
        return view

    def intro_view(f, t):
        z = lerp(1.0, 1.07, EASE["io"](clamp(t / INTRO)))
        M = np.float32([[z, 0, W / 2 - z * W / 2], [0, z, H / 2 - z * H / 2]])
        view = cv2.warpAffine(P0.img, M, (W, H), flags=cv2.INTER_CUBIC)
        row = None
        for k in range(3):
            if 0.2 + k * 1.0 <= t < 1.2 + k * 1.0:
                row = k
        if row is not None:
            dim = np.full((H, W), 0.52, np.float32)
            y0, y1 = bands[row][0] * z - 8, bands[row][1] * z + 18
            u = clamp((t - (0.2 + row)) / 0.25)
            ys = np.arange(H, dtype=np.float32)
            win = np.clip((ys - (y0 - 20)) / 20, 0, 1) * np.clip(((y1 + 20) - ys) / 20, 0, 1)
            dim = 1 - (1 - 0.52) * (1 - win[:, None] * u)
            view = (view.astype(np.float32) * dim[..., None]).astype(np.uint8)
            cv2.rectangle(view, (14, int(y0)), (W - 14, int(y1)), (70, 190, 245), 2, cv2.LINE_AA)
        return view

    class _S:
        frames = int(round(dur * FPS))

        def render(self, f):
            t = f / FPS
            tc = t - INTRO
            if t < INTRO - 0.5:
                view = intro_view(f, t)
            elif t < INTRO:
                u = (t - (INTRO - 0.5)) / 0.5
                view = cv2.addWeighted(intro_view(f, t), 1 - u, render_stage_view(f, t, max(0.0, tc)), u, 0)
            else:
                view = render_stage_view(f, t, tc)
            view = grade(view, gain=(0.97, 1.0, 1.03), bloom=0.24, bloom_thr=205, vig=0.36, grain=3, seed=f)
            return view

    return _S()


BUILDERS = {"S12": build}
