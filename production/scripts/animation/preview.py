"""Render a few frames of given shots into a contact sheet (QC / look-dev)."""
import sys, os, time, importlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2
from registry import REG

ids = sys.argv[1].split(",")
fr = [float(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["0.05", "0.35", "0.65", "0.95"])]
dur = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
rows = []
for sid in ids:
    t0 = time.time()
    sh = REG[sid](dur)
    print(sid, "build", round(time.time() - t0, 2), "s; frames", sh.frames)
    tiles = []
    for k in fr:
        f = min(sh.frames - 1, int(k * sh.frames))
        t1 = time.time()
        im = sh.render(f)
        print("  frame", f, "render", round(time.time() - t1, 2), "s")
        tiles.append(cv2.resize(im, (640, 360), interpolation=cv2.INTER_AREA))
    rows.append(np.hstack(tiles))
out = "/app/production/renders/previews/preview_" + "_".join(ids) + ".jpg"
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 86])
print("saved", out)
