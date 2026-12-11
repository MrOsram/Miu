"""Exports review/intermediate artefacts: in-between strip of the pose morphs (S12), keyframe sheet copy, lossless prototype of S34."""
import sys, os, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib")); sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cv2, imageio_ffmpeg
import chase
from registry import REG
P = "/app/production"
pz = chase.Poses()
rows = []
for (i, j) in ((3, 9), (8, 10), (15, 17), (18, 19)):
    tiles = []
    for k in range(9):
        a = pz.alpha[i] if k == 0 else pz.alpha[j] if k == 8 else pz.morph(i, j, k / 8)
        t = np.full((chase.CH, chase.CW, 3), (110, 170, 205), np.uint8)
        t[a > 0.5] = (10, 9, 13)
        tiles.append(cv2.resize(t, (256, 128)))
    rows.append(np.hstack(tiles))
os.makedirs(f"{P}/animation/inbetweens", exist_ok=True)
cv2.imwrite(f"{P}/animation/inbetweens/pose_morph_strips.png", np.vstack(rows))
os.makedirs(f"{P}/animation/keyframes", exist_ok=True)
import shutil
shutil.copy(f"{P}/assets/references/pose_sprites.jpg", f"{P}/animation/keyframes/ronin_pose_keyframes.jpg")
# lossless prototype: the slash (S34), frames 10..90
sh = REG["S34"](6)
ff = imageio_ffmpeg.get_ffmpeg_exe()
out = f"{P}/renders/previews/prototype_S34_full-moon-slash_lossless.mkv"
pipe = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "0", "-preset", "veryfast", "-pix_fmt", "yuv444p", out], stdin=subprocess.PIPE)
for f in range(10, 76):
    pipe.stdin.write(sh.render(f).tobytes())
pipe.stdin.close(); pipe.wait()
print("samples exported", os.path.getsize(out) // 1048576, "MB")
