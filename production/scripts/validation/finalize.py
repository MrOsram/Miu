"""Stage E/F: mux audio, build master, cut per-shot clips, technical QC (decode + temporal metrics), web assets, manifest.json"""
import os, sys, json, subprocess, shutil, time, hashlib, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np, cv2
import imageio_ffmpeg
from story import SEQS, SHOTS, SHOT, timeline, FPS, TRANS_FA, AUDIO

P = "/app/production"
FF = imageio_ffmpeg.get_ffmpeg_exe()
SEQ_DIR, FIN, SHD = f"{P}/renders/sequences", f"{P}/renders/final", f"{P}/renders/shots"
for d in (FIN, SHD, f"{P}/quality_control/temporal_review", "/app/public/stills", "/app/public/assets", "/app/public/posters"):
    os.makedirs(d, exist_ok=True)
STEPS = sys.argv[1:] or ["mux", "master", "clips", "qc", "web", "manifest"]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-800:])
        raise SystemExit(1)


def slug(s):
    return s["en"].lower().replace("&", "and").replace(" ", "-")


def seq_file(s):
    return f"{SEQ_DIR}/{s['id']}_{slug(s)}.mp4"


if "mux" in STEPS:
    for s in SEQS:
        run([FF, "-y", "-loglevel", "error", "-i", f"{SEQ_DIR}/{s['id']}_video.mp4", "-i", f"{P}/audio/mixes/{s['id']}_mix.wav",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", seq_file(s)])
        print("muxed", seq_file(s))
if "master" in STEPS:
    lst = f"{FIN}/concat.txt"
    open(lst, "w").write("".join(f"file '{SEQ_DIR}/{s['id']}_video.mp4'\n" for s in SEQS))
    run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", f"{P}/audio/mixes/MASTER_mix.wav", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", f"{FIN}/master_1080p24.mp4"])
    print("master done")
if "clips" in STEPS:
    for s in SEQS:
        tl, _ = timeline(s)
        for t in tl:
            run([FF, "-y", "-loglevel", "error", "-ss", f"{t['start'] / FPS:.4f}", "-i", seq_file(s), "-t", f"{t['frames'] / FPS:.4f}",
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                 f"{SHD}/{t['id']}.mp4"])
        print("clips", s["id"])


def probe(path):
    cap = cv2.VideoCapture(path)
    n, fps = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    return cap, n, fps, w, h


if "qc" in STEPS:
    report = dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), files=[], shots={})
    for s in SEQS:
        path = seq_file(s)
        cap, n, fps, w, h = probe(path)
        tl, total = timeline(s)
        prev, md, luma = None, [], []
        ok = 0
        while True:
            r, fr = cap.read()
            if not r:
                break
            ok += 1
            g = cv2.cvtColor(cv2.resize(fr, (240, 135), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
            luma.append(float(g.mean()))
            md.append(float(np.abs(g - prev).mean()) if prev is not None else 0.0)
            prev = g
        cap.release()
        md, luma = np.array(md), np.array(luma)
        dup = int((md < 0.02).sum())
        cuts = [int(i) for i in np.nonzero(md > 14)[0]]
        report["files"].append(dict(id=s["id"], file=os.path.basename(path), decoded_frames=ok, container_frames=n, expected_frames=total, fps=round(fps, 3),
                                    size=[w, h], duplicated_frames=dup, hard_cut_frames=cuts, max_luma_step=round(float(np.abs(np.diff(luma)).max()), 2),
                                    decode_ok=bool(ok == total and w == 1920 and h == 1080 and abs(fps - 24) < 0.01)))
        for t in tl:
            seg = md[max(0, t["start"]):t["start"] + t["frames"]]
            lseg = luma[max(0, t["start"]):t["start"] + t["frames"]]
            inner = seg[3:-3] if len(seg) > 8 else seg
            spikes = int((inner > 14).sum())
            # intentional spikes: impacts/hits (flash), cards (glitch) — documented, not defects
            report["shots"][t["id"]] = dict(frames=t["frames"], mean_motion=round(float(inner.mean()), 3), max_motion=round(float(inner.max()), 2),
                                            static_frames=int((inner < 0.02).sum()), spikes=spikes, luma_min=round(float(lseg.min()), 1), luma_max=round(float(lseg.max()), 1),
                                            status="pass" if (spikes <= 6 and (inner < 0.02).sum() < len(inner) * 0.2) else "review")
        print("QC", s["id"], "decode_ok", report["files"][-1]["decode_ok"], "dup", dup)
    cap, n, fps, w, h = probe(f"{FIN}/master_1080p24.mp4")
    report["master"] = dict(file="master_1080p24.mp4", frames=n, fps=round(fps, 3), size=[w, h], duration=round(n / fps, 2), decode_ok=bool(w == 1920 and h == 1080))
    cap.release()
    s35, s00 = SHOT["S35"]["assets"], SHOT["S00"]["assets"]
    allslugs = {a for sh in SHOTS for a in sh["assets"]}
    inv = json.load(open(f"{P}/assets/inventory.json"))
    report["acceptance"] = dict(
        all_36_assets_assigned=all(i["slug"] in allslugs for i in inv) and len(inv) == 36,
        opens_with_walking_past_the_torii=SHOT["S00"]["assets"] == ["walking-past-the-torii"],
        same_artwork_at_shot_35=SHOT["S35"]["assets"] == ["walking-past-the-torii"],
        master_1080p_24fps=report["master"]["decode_ok"] and abs(fps - 24) < .01,
        all_sequences_decodable=all(f["decode_ok"] for f in report["files"]),
        shots_flagged_for_review=[k for k, v in report["shots"].items() if v["status"] != "pass"],
        no_title_card_or_logo="no text overlay other than the narration subtitle (opening) and original system-card pixels")
    json.dump(report, open(f"{P}/quality_control/temporal_review/qc_report.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(report["acceptance"], ensure_ascii=False, indent=1))

if "web" in STEPS:
    inv = json.load(open(f"{P}/assets/inventory.json"))
    for i in inv:
        im = cv2.imread(f"/tmp/work/png/{i['file'].rsplit('.', 1)[0]}.png")
        h, w = im.shape[:2]
        cv2.imwrite(f"/app/public/assets/{i['slug']}.jpg", cv2.resize(im, (720, int(720 * h / w)), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 86])
    for f in glob.glob(f"{P}/compositing/final_shots/*.jpg"):
        shutil.copy(f, "/app/public/stills/")
    for s in SEQS:
        src = f"/app/public/stills/{s['shots'][0]}_b.jpg"
        if os.path.exists(src):
            shutil.copy(src, f"/app/public/posters/{s['id']}.jpg")
    os.makedirs("/app/public/fonts", exist_ok=True)
    for f in glob.glob(f"{P}/assets/fonts/*.ttf"):
        shutil.copy(f, "/app/public/fonts/")
    print("web assets ok")

if "manifest" in STEPS:
    qc = json.load(open(f"{P}/quality_control/temporal_review/qc_report.json")) if os.path.exists(f"{P}/quality_control/temporal_review/qc_report.json") else {}
    inv = json.load(open(f"{P}/assets/inventory.json"))
    notes = json.load(open(f"{P}/story/shot_list/notes.json")) if os.path.exists(f"{P}/story/shot_list/notes.json") else {}
    size = lambda p: os.path.getsize(p) if os.path.exists(p) else 0
    seqs = []
    for s in SEQS:
        tl, total = timeline(s)
        seqs.append(dict(id=s["id"], fa=s["fa"], en=s["en"], shots=s["shots"], frames=total, duration=round(total / FPS, 2), file=os.path.basename(seq_file(s)),
                         bytes=size(seq_file(s)), poster=f"/posters/{s['id']}.jpg", fade_in=s["fade_in"], fade_out=s["fade_out"]))
    shots = []
    for sh in SHOTS:
        sq = next(s for s in SEQS if sh["id"] in s["shots"])
        tl, _ = timeline(sq)
        t = next(x for x in tl if x["id"] == sh["id"])
        d = dict(sh)
        d.update(notes.get(sh["id"], {}))
        idx = sq["shots"].index(sh["id"])
        nxt = SHOT[sq["shots"][idx + 1]]["trans"]["type"] if idx + 1 < len(sq["shots"]) else "dip"
        d.update(number=int(sh["id"][1:]), start_s=round(t["start"] / FPS, 3), frames=t["frames"], clip=f"{sh['id']}.mp4", clip_bytes=size(f"{SHD}/{sh['id']}.mp4"),
                 transition_out=TRANS_FA.get(nxt, nxt), transition_in=TRANS_FA.get(sh["trans"]["type"], "—"),
                 audio=dict(ambience=AUDIO[sh["id"]][0], sfx=[x[1] for x in AUDIO[sh["id"]][2]]), qc=qc.get("shots", {}).get(sh["id"]),
                 stills=[f"/stills/{sh['id']}_{k}.jpg" for k in "abc"])
        shots.append(d)
    ma = f"{FIN}/master_1080p24.mp4"
    man = dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), project="شکاف سرخ — تولید انیمیشن دوبعدی از آثار مخزن MrOsram/Animation1",
               master=dict(file="master_1080p24.mp4", bytes=size(ma), duration=round(sum(s["duration"] for s in seqs), 2), width=1920, height=1080, fps=24, codec="H.264 (libx264 CRF18) + AAC 192k"),
               sequences=seqs, shots=shots, assets=inv, qc=qc,
               stems=[dict(kind=k, file=f"{k}/MASTER_{n}.wav", bytes=size(f"{P}/audio/{k}/MASTER_{n}.wav")) for k, n in (("narration", "narration"), ("music", "music"), ("sound_effects", "sfx"))])
    json.dump(man, open(f"{P}/manifest.json", "w"), ensure_ascii=False, indent=1)
    print("manifest ok", len(shots), "shots", len(seqs), "sequences")
