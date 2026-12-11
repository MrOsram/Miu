#!/usr/bin/env python3
"""Create a 5-second, loopable 2.5D motion pass from frame 35.

The source illustration remains intact. OpenCV remap fields animate only manually
bounded/colour-segmented regions (cloak, red leaves, blue-grey clouds, water), then
FFmpeg encodes the generated frames to H.264 MP4.
"""
from __future__ import annotations

import argparse
import math
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pillow_avif  # registers AVIF decoding with Pillow
from PIL import Image
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "35-walking-past-the-torii.avif"
OUTPUT = Path(tempfile.gettempdir()) / "miu-frame35-intro.mp4"
POSTER = ROOT / "assets" / "frame35-poster.jpg"
FPS = 24
DURATION = 5.0
FRAME_COUNT = int(FPS * DURATION)


def polygon_mask(height: int, width: int, points: list[tuple[int, int]]) -> np.ndarray:
    mask = np.zeros((height, width), dtype=np.uint8)
    cv2.fillPoly(mask, [np.asarray(points, dtype=np.int32)], 255)
    return mask.astype(np.float32) / 255.0


def soft_mask(mask: np.ndarray, sigma: float, dilate: int = 0) -> np.ndarray:
    if dilate:
        size = dilate * 2 + 1
        mask = cv2.dilate(mask, np.ones((size, size), np.uint8))
    return np.clip(cv2.GaussianBlur(mask, (0, 0), sigmaX=sigma, sigmaY=sigma), 0.0, 1.0)


def build_masks(rgb: np.ndarray) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
    height, width = rgb.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    r, g, b = [rgb[:, :, channel].astype(np.float32) for channel in range(3)]
    luma = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)

    # Red maple leaves in the upper-left canopy. Colour segmentation keeps the
    # moon, character, and architecture out of this wind pass.
    canopy_zone = polygon_mask(height, width, [
        (0, 0), (625, 0), (690, 190), (620, 355), (390, 430), (0, 470),
    ])
    red_leaves = (
        (r > 58)
        & (r > g * 1.20)
        & (r > b * 1.13)
        & (yy < 450)
        & (xx < 700)
    ).astype(np.float32)
    tree = soft_mask(canopy_zone * red_leaves, sigma=2.0, dilate=2)

    # Flow only the loose, trailing black cloth to the left of the ronin's back.
    # A dark-pixel threshold inside a hand-drawn search polygon avoids moving
    # the face, moon, sword, and most of the body.
    cape_zone = polygon_mask(height, width, [
        (828, 300), (780, 306), (742, 325), (706, 324), (677, 343),
        (637, 345), (608, 366), (562, 367), (531, 384), (477, 394),
        (519, 401), (482, 423), (568, 416), (531, 443), (607, 424),
        (574, 459), (655, 430), (625, 469), (704, 435), (680, 490),
        (758, 442), (804, 474), (850, 410),
    ])
    dark_cloth = ((luma < 62) & (xx < 855) & (yy > 285) & (yy < 520)).astype(np.float32)
    cape = soft_mask(cape_zone * dark_cloth, sigma=2.2, dilate=3)

    # Blue-grey cloud banks drift very slightly. The warm moon and foreground
    # are explicitly excluded; dark roof/torii silhouettes fail the luminance
    # threshold and stay fixed.
    sky_zone = polygon_mask(height, width, [
        (0, 0), (width - 1, 0), (width - 1, 620), (0, 660),
    ])
    blue_clouds = (
        (b > r * 1.09)
        & (b > g * 0.99)
        & (luma > 47)
        & (luma < 178)
    ).astype(np.float32)
    cloud = sky_zone * blue_clouds
    moon_cut = np.zeros((height, width), dtype=np.uint8)
    cv2.ellipse(moon_cut, (1000, 205), (224, 218), 0, 0, 360, 255, -1, cv2.LINE_AA)
    cloud *= 1.0 - (moon_cut.astype(np.float32) / 255.0)
    canopy_cut = polygon_mask(height, width, [
        (0, 0), (630, 0), (710, 175), (640, 365), (390, 445), (0, 485),
    ])
    cloud *= 1.0 - canopy_cut
    # Keep the ronin's silhouette and the sword stable rather than sliding the
    # background through their edges.
    figure_cut = polygon_mask(height, width, [
        (630, 205), (890, 214), (1020, 335), (1055, 565), (1018, 785),
        (955, 1008), (505, 1008), (555, 808), (595, 620), (520, 480),
        (575, 350),
    ])
    cloud *= 1.0 - figure_cut
    cloud = soft_mask(cloud, sigma=5.0)

    # Water surface and reflections occupy the lower band. A cut-out protects
    # the ronin and the diagonal katana; a feathered shoreline avoids a hard seam.
    water_zone = polygon_mask(height, width, [
        (0, 853), (210, 838), (430, 850), (660, 873), (880, 868),
        (1070, 832), (1270, 810), (1510, 785), (width - 1, 760),
        (width - 1, height - 1), (0, height - 1),
    ])
    figure_water_cut = polygon_mask(height, width, [
        (655, 410), (870, 405), (980, 550), (1008, 752), (958, 860),
        (900, height - 1), (548, height - 1), (602, 790), (625, 610),
        (562, 480),
    ])
    sword_cut = polygon_mask(height, width, [
        (922, 748), (950, 730), (1215, height - 1), (1170, height - 1),
    ])
    water = water_zone * (1.0 - figure_water_cut) * (1.0 - sword_cut)
    water = soft_mask(water, sigma=4.0)

    return {"cape": cape, "tree": tree, "cloud": cloud, "water": water}, xx, yy


def mask_report(masks: dict[str, np.ndarray]) -> None:
    for name, mask in masks.items():
        ys, xs = np.where(mask > 0.18)
        if len(xs):
            print(f"{name:6}: {len(xs):>8,} active pixels; bbox x={xs.min()}..{xs.max()}, y={ys.min()}..{ys.max()}")
        else:
            print(f"{name:6}: no segmented pixels")


def animate_frame(
    base: np.ndarray,
    masks: dict[str, np.ndarray],
    xx: np.ndarray,
    yy: np.ndarray,
    time_s: float,
) -> np.ndarray:
    if time_s <= 0.0:
        return base.copy()

    tau = 2.0 * math.pi
    phase_cloud = tau * time_s / DURATION
    phase_cape = tau * 2.0 * time_s / DURATION
    phase_tree = tau * 3.0 * time_s / DURATION
    phase_water = tau * 2.0 * time_s / DURATION

    cape = masks["cape"]
    tree = masks["tree"]
    cloud = masks["cloud"]
    water = masks["water"]

    free_edge = np.clip((835.0 - xx) / 355.0, 0.0, 1.0)
    cape_dx = free_edge * (
        10.5 * np.sin(phase_cape + (yy - 340.0) * 0.035 + (835.0 - xx) * 0.012)
        + 2.2 * np.sin(phase_cape * 2.0 + (yy - 300.0) * 0.061)
    )
    cape_dy = free_edge * 3.6 * np.sin(phase_cape + (835.0 - xx) * 0.022 + yy * 0.012)

    tree_dx = 9.0 * np.sin(phase_tree + xx * 0.010 + yy * 0.014)
    tree_dy = 4.5 * np.sin(phase_tree + xx * 0.006 - yy * 0.012)

    cloud_dx = 14.0 * np.sin(phase_cloud + yy * 0.012) + 3.5 * np.sin(phase_cloud * 2.0 + xx * 0.003)
    cloud_dy = 3.0 * np.sin(phase_cloud + xx * 0.002)

    water_space_a = tau * yy / 58.0 + tau * xx / 620.0
    water_space_b = tau * yy / 93.0 - tau * xx / 810.0
    wave_a = np.sin(water_space_a + phase_water) - np.sin(water_space_a)
    wave_b = np.sin(water_space_b - phase_water) - np.sin(water_space_b)
    water_dx = 3.6 * wave_a + 1.25 * wave_b
    water_dy = 1.6 * wave_b

    dx = cape * cape_dx + tree * tree_dx + cloud * cloud_dx + water * water_dx
    dy = cape * cape_dy + tree * tree_dy + cloud * cloud_dy + water * water_dy

    height, width = base.shape[:2]
    map_x = np.clip(xx - dx, 0, width - 1).astype(np.float32)
    map_y = np.clip(yy - dy, 0, height - 1).astype(np.float32)
    warped = cv2.remap(base, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    alpha = np.maximum.reduce((cape, tree, cloud, water))[:, :, None]
    mixed = base.astype(np.float32) * (1.0 - alpha) + warped.astype(np.float32) * alpha
    return np.clip(mixed, 0, 255).astype(np.uint8)


def write_animation(output: Path, debug_masks: Path | None = None) -> None:
    cv2.setNumThreads(2)
    if not SOURCE.exists():
        raise FileNotFoundError(f"Frame 35 not found: {SOURCE}")

    image = Image.open(SOURCE).convert("RGB")
    rgb_full = np.asarray(image, dtype=np.uint8)
    masks_full, xx_full, yy_full = build_masks(rgb_full)
    mask_report(masks_full)

    # H.264 yuv420p needs even dimensions. Crop four pixels from each side and
    # one bottom row; the source composition is otherwise unchanged.
    crop = (slice(0, 1008), slice(4, 1796))
    base = np.ascontiguousarray(rgb_full[crop])
    masks = {name: np.ascontiguousarray(mask[crop]) for name, mask in masks_full.items()}
    # Remap coordinates must be relative to the cropped 1792px-wide frame.
    xx = np.ascontiguousarray(xx_full[crop] - 4.0)
    yy = np.ascontiguousarray(yy_full[crop])
    height, width = base.shape[:2]

    POSTER.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(base).save(POSTER, format="JPEG", quality=93, optimize=True)

    if debug_masks is not None:
        debug_masks.parent.mkdir(parents=True, exist_ok=True)
        panels = []
        for name in ("cape", "tree", "cloud", "water"):
            panel = np.clip(masks[name] * 255, 0, 255).astype(np.uint8)
            panels.append(cv2.cvtColor(panel, cv2.COLOR_GRAY2RGB))
        preview = np.concatenate(panels, axis=1)
        Image.fromarray(preview).save(debug_masks)

    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "bgr24",
        "-video_size", f"{width}x{height}", "-framerate", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", str(DURATION),
        str(output),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert process.stdin is not None
    try:
        for index in range(FRAME_COUNT):
            time_s = index / FPS
            frame_rgb = animate_frame(base, masks, xx, yy, time_s)
            frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
            process.stdin.write(frame_bgr.tobytes())
            if index % 24 == 0:
                print(f"Rendered frame {index + 1}/{FRAME_COUNT}")
        process.stdin.close()
    except BaseException:
        process.kill()
        raise
    return_code = process.wait()
    if return_code:
        raise RuntimeError(f"FFmpeg exited with code {return_code}")
    print(f"Wrote {output} ({output.stat().st_size:,} bytes), {FRAME_COUNT} frames at {FPS} fps")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--debug-masks", type=Path, default=None, help="optionally save a four-mask inspection strip")
    args = parser.parse_args()
    write_animation(args.output.resolve(), args.debug_masks.resolve() if args.debug_masks else None)


if __name__ == "__main__":
    main()
