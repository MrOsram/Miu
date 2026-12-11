"""Render one sequence (video only) with transitions: python render_sequence.py SEQ01 [first_frame last_frame]
Frames are streamed to ffmpeg (H.264, yuv420p, 24 fps). Audio is muxed later by finalize.py."""
import sys, os, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, os.path.join(HERE, "..", "animation"))
import numpy as np, cv2
import imageio_ffmpeg
from story import SEQS, SHOT, timeline, FPS
from registry import REG

OUT = "/app/production/renders/sequences"
STILLS = "/app/production/compositing/final_shots"
os.makedirs(OUT, exist_ok=True)
os.makedirs(STILLS, exist_ok=True)


def main(sid):
    seq = next(s for s in SEQS if s["id"] == sid)
    tl, total = timeline(seq)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    path = f"{OUT}/{sid}_video.mp4"
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    shots = {}

    def get(i):
        if i not in shots:
            t = tl[i]
            shots[i] = REG[t["id"]](SHOT[t["id"]]["dur"])
            for k in [k for k in shots if k < i - 1]:
                del shots[k]
        return shots[i]

    t0 = time.time()
    black = np.zeros((1080, 1920, 3), np.uint8)
    for F in range(total):
        act = [i for i, t in enumerate(tl) if t["start"] <= F < t["start"] + t["frames"]]
        if len(act) == 1:
            i = act[0]
            fr = get(i).render(F - tl[i]["start"])
        else:
            a, b = act[0], act[1]
            fa = get(a).render(F - tl[a]["start"])
            fb = get(b).render(F - tl[b]["start"])
            u = (F - tl[b]["start"] + 0.5) / tl[b]["overlap"]
            if tl[b]["type"] == "dip":
                fr = cv2.addWeighted(fa, 1 - 2 * u, black, 2 * u, 0) if u < 0.5 else cv2.addWeighted(black, 2 - 2 * u, fb, 2 * u - 1, 0)
            else:
                fr = cv2.addWeighted(fa, 1 - u, fb, u, 0)
        fi, fo = seq["fade_in"], seq["fade_out"]
        k = 1.0
        if fi and F < fi:
            k = min(k, (F + 1) / fi)
        if fo and F >= total - fo:
            k = min(k, (total - F) / fo)
        if k < 1:
            fr = (fr.astype(np.float32) * k).astype(np.uint8)
        pipe.stdin.write(fr.tobytes())
        # stills for review: first / mid / last frame of every shot
        for i in act:
            lf = F - tl[i]["start"]
            n = tl[i]["frames"]
            if lf in (2, n // 2, n - 3):
                tag = {2: "a", n // 2: "b", n - 3: "c"}[lf]
                cv2.imwrite(f"{STILLS}/{tl[i]['id']}_{tag}.jpg", cv2.resize(fr, (960, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
        if F % 120 == 0:
            print(f"{sid} frame {F}/{total} ({time.time() - t0:.0f}s)", flush=True)
    pipe.stdin.close()
    pipe.wait()
    print(f"{sid} DONE frames={total} in {time.time() - t0:.0f}s -> {path}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
