"""Stage A: extract the individual key poses from '06-samurai-chase-sequence'.

The sheet has 3 rows of silhouettes on a golden backdrop. Poses are segmented
by darkness + connected components and assigned to hand-verified pose centres.
Output: RGBA sprites (black silhouette, anti-aliased alpha) + poses.json (anchors, tips)
"""
import os, json, sys
import numpy as np, cv2

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from core import png_path

OUT = "/app/production/assets/characters/ronin_poses"
os.makedirs(OUT, exist_ok=True)
im = cv2.imread(png_path("06-samurai-chase-sequence"))
H0, W0 = im.shape[:2]
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
dark = (g < 78).astype(np.uint8)

# ground strips = long runs of rows that are mostly dark
frac = dark.mean(1)
strips, y = [], 0
while y < H0:
    if frac[y] > 0.45 and y > 260:
        y0 = y
        while y < H0 and frac[y] > 0.45:
            y += 1
        if y - y0 >= 10:
            strips.append((y0, y))
    y += 1
print("ground strips", strips)
bands = [(0, strips[0][0]), (strips[0][1], strips[1][0]), (strips[1][1], strips[2][0])]
S = 1600 / 1568
centers = [
    [130, 295, 500, 715, 935, 1120, 1320, 1480],
    [130, 320, 540, 760, 950, 1160, 1400],
    [140, 330, 630, 900, 1080, 1270, 1460],
]
names = ["R1P1 stand", "R1P2 turn", "R1P3 draw-lunge", "R1P4 blade-extended", "R1P5 raise", "R1P6 thrust",
         "R1P7 crouch-run", "R1P8 low", "R2P1 lean-run", "R2P2 coil", "R2P3 lunge", "R2P4 lunge-2", "R2P5 guard-lunge",
         "R2P6 guard-stand", "R2P7 wide-stance", "R3P1 attack", "R3P2 attack-2", "R3P3 long-lunge", "R3P4 leap",
         "R3P5 somersault", "R3P6 landing-crouch", "R3P7 final-stand"]
meta, idx = [], 0
GR = 13  # grass strip height removed before labelling (restored per pose afterwards)
for r, (b0, b1) in enumerate(bands):
    sub = dark[b0:b1].copy()
    bh = b1 - b0
    sub[: int(bh * (0.38 if r == 0 else 0.34)), :290] = 0   # maple leaves, top-left
    sub[:(46 if r == 0 else 14), :] = 0                      # dark cloud band at the top of row 1
    if r > 0:
        sub[:, 1512:] = 0                                   # rocky mound / posts at right edge
    nog = sub.copy()
    nog[bh - GR:, :] = 0
    n, lab, st, cen = cv2.connectedComponentsWithStats(nog, 8)
    body = [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] >= 2500 and (st[c, 1] + st[c, 3]) >= 0.5 * bh]  # floating pagodas/torii excluded
    cs = [cc * S for cc in centers[r]]
    # pose index for each pixel of each body component (split merged ones at the emptiest column)
    pose_mask = {k: np.zeros_like(nog) for k in range(len(cs))}
    owned = []
    for c in body:
        x0, x1 = st[c, 0], st[c, 0] + st[c, 2]
        inside = [k for k, cx in enumerate(cs) if x0 - 25 <= cx <= x1 + 25]
        if not inside:
            continue
        m = (lab == c)
        if len(inside) == 1:
            pose_mask[inside[0]] |= m.astype(np.uint8)
        else:
            cuts = []
            for a_, b_ in zip(inside[:-1], inside[1:]):
                lo, hi = int(cs[a_] + 0.35 * (cs[b_] - cs[a_])), int(cs[a_] + 0.65 * (cs[b_] - cs[a_]))
                colsum = m[:, lo:hi].sum(0)
                cuts.append(lo + int(np.argmin(colsum)))
            xs_ = np.arange(m.shape[1])
            kk = np.searchsorted(cuts, xs_, side="right")
            for j, k in enumerate(inside):
                sel = (kk == j)[None, :] & m
                pose_mask[k] |= sel.astype(np.uint8)
        owned.append(c)
    # attach small touching components (swords, scarves, hair wisps)
    for k in range(len(cs)):
        if pose_mask[k].sum() == 0:
            print("WARNING: empty pose", r, k)
            continue
        dist = cv2.distanceTransform((pose_mask[k] == 0).astype(np.uint8), cv2.DIST_L2, 3)
        for c in range(1, n):
            if c in owned or st[c, cv2.CC_STAT_AREA] < 30 or st[c, cv2.CC_STAT_AREA] >= 2500:
                continue
            mm = lab == c
            if dist[mm].min() < 6:
                pose_mask[k] |= mm.astype(np.uint8)
    for k in range(len(cs)):
        m = pose_mask[k]
        if m.sum() == 0:
            continue
        if r == 0 and k == 7:
            m[: int(bh * 0.58)] = 0                          # pagoda/torii in the mist above the crouching pose
        ys, xs = np.nonzero(m)
        # restore grass/feet band under this pose
        bx0, bx1 = max(0, xs.min() - 4), min(W0, xs.max() + 5)
        m[bh - GR:, bx0:bx1] = sub[bh - GR:, bx0:bx1]
        ys, xs = np.nonzero(m)
        x0, x1, y0_, y1_ = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        pad = 6
        x0, y0_ = max(0, x0 - pad), max(0, y0_ - pad)
        x1, y1_ = min(W0, x1 + pad), min(bh, y1_ + pad)
        gl = g[b0:b1][y0_:y1_, x0:x1].astype(np.float32)
        reg = cv2.dilate(m, np.ones((5, 5), np.uint8))[y0_:y1_, x0:x1].astype(np.float32)
        alpha = np.clip((125 - gl) / 60.0, 0, 1) * reg
        rgba = np.zeros(alpha.shape + (4,), np.uint8)
        rgba[..., 3] = (alpha * 255).astype(np.uint8)
        rgba[..., :3] = 8
        cv2.imwrite(f"{OUT}/pose_{idx:02d}.png", rgba)
        bin_ = alpha > 0.5
        hh, ww = bin_.shape
        low = bin_[int(hh * 0.80):]
        ly, lx = np.nonzero(low)
        foot_x = float(lx.mean()) if len(lx) else ww / 2
        ys2, xs2 = np.nonzero(bin_[: max(8, hh - 20)])   # tips are measured above the grass at the feet
        tip_r = [int(xs2.max()), int(ys2[xs2 == xs2.max()].mean())]
        tip_t = [int(xs2[ys2 == ys2.min()].mean()), int(ys2.min())]
        tip_l = [int(xs2.min()), int(ys2[xs2 == xs2.min()].mean())]
        meta.append(dict(index=idx, name=names[idx], row=r + 1, col=k + 1, size=[ww, hh],
                         foot=[foot_x, float(hh - pad)], tip_right=tip_r, tip_top=tip_t, tip_left=tip_l,
                         sheet_bbox=[int(x0), int(b0 + y0_), int(x1), int(b0 + y1_)]))
        idx += 1
json.dump(dict(source="06-samurai-chase-sequence", sheet_size=[W0, H0], bands=bands, poses=meta),
          open(OUT + "/poses.json", "w"), indent=1)
cols, tile = 8, 230
sheetim = np.full((3 * tile, cols * tile, 3), (110, 165, 200), np.uint8)
for m in meta:
    p = cv2.imread(f"{OUT}/pose_{m['index']:02d}.png", cv2.IMREAD_UNCHANGED)
    s = min((tile - 20) / p.shape[1], (tile - 28) / p.shape[0])
    p = cv2.resize(p, (max(1, int(p.shape[1] * s)), max(1, int(p.shape[0] * s))), interpolation=cv2.INTER_AREA)
    ox, oy = (m["index"] % cols) * tile, (m["index"] // cols) * tile
    a = p[..., 3:4].astype(np.float32) / 255
    y1 = oy + tile - 6 - p.shape[0]
    x1 = ox + 10
    roi = sheetim[y1:y1 + p.shape[0], x1:x1 + p.shape[1]]
    roi[:] = (roi * (1 - a) + p[..., :3] * a).astype(np.uint8)
    cv2.putText(sheetim, f"{m['index']} {m['name']}", (ox + 4, oy + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1)
cv2.imwrite("/app/production/assets/references/pose_sprites.jpg", sheetim, [cv2.IMWRITE_JPEG_QUALITY, 88])
print("poses:", idx)
