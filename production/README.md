# Production pipeline (2D anime from the 36 repository assets)

Source: https://github.com/MrOsram/Animation1 (36 images; originals are copied read-only to `assets/originals/`).

> Distribution note: the ZIP used for this checkout contains the pipeline source, metadata, logs, and reports, but omits the original image binaries and rendered MP4/WAV files described below. The website therefore shows metadata-based placeholders and disables media playback/downloads. Reproduction requires separately obtaining the original source images and the listed tools.

## What was really executed
| Stage | Tool | Result |
|---|---|---|
| A. asset inspection | Pillow(+avif), OpenCV, SHA-256, k-means | `assets/inventory.json` (36 assets, all decoded; zip == images/) |
| A. pose extraction | OpenCV connected components | 22 RGBA key poses from `06-samurai-chase-sequence` -> `assets/characters/ronin_poses/` |
| B. story | `scripts/story.py` | 37 shots (S00 cold open + S01..S36), 8 sequences, `story/shot_list/shots.json`, `story/storyboard/storyboard.md` |
| C/D. animation | `scripts/lib/*`, `scripts/animation/*` | deformation-field rig, pose-to-pose morphs (optical flow), trail reveal, fire-propagation morph, particles, glitch |
| E/F. render | FFmpeg (libx264 CRF18) | `renders/sequences/*.mp4`, `renders/final/master_1080p24.mp4`, `renders/shots/S*.mp4` |
| audio | Piper TTS (executed), procedural SFX/score (NumPy/SciPy) | `audio/{narration,music,sound_effects}` + mixes |
| QC | OpenCV decode + temporal metrics | `quality_control/temporal_review/qc_report.json` |

## Not executed (so not claimed)
Blender, Grease Pencil, OpenToonz, Krita, any generative image/video model. In-betweens are computed (optical-flow morphs of the real key drawings), not hand-drawn.
Repository images are only <=1800 px wide (metadata declares up to 6688 px); master frames are upscaled. Archives P2/P4/P5/P7/P9 referenced in metadata are not in the repository.

## Reproduce
```
pip install -r requirements.txt
python3 scripts/asset_processing/inventory.py && python3 scripts/asset_processing/extract_poses.py
for s in SEQ00 SEQ01 SEQ02 SEQ03 SEQ04 SEQ05 SEQ06 SEQ07; do python3 scripts/rendering/render_sequence.py $s; done
python3 scripts/rendering/build_audio.py
python3 scripts/validation/finalize.py          # mux, master, per-shot clips, QC, manifest
```
Working PNG copies are expected in `$PROD_WORK/png` (default /tmp/work/png), decoded from the originals.

## Known limitations / QC notes
- Shots S17 and S32 are flagged by the automated temporal check because of intentional impact flashes (not defects).
- Manual visual QC was done on first/middle/last stills of every shot and on look-dev contact sheets; not every one of the 5,412 frames was individually inspected.
