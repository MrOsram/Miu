#!/usr/bin/env python3
"""Assemble frame 35 and the numbered 01–08 city-fire progression.

The 25-second H.264 video retains the five-second frame-35 motion pass, then
shows original artworks 01–06 in order, followed by the supplied 07 and 08
scenes. The final two scenes locally animate the girl's ponytail, a banner, and
smoke clouds; no replacement artwork is generated.
"""
from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pillow_avif
from PIL import Image
import imageio_ffmpeg

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from animate_frame35 import write_animation  # noqa: E402
from animate_final_scenes import (  # noqa: E402
    SCENE_FILES,
    SCENE_SECONDS,
    animate_scene,
    build_scene,
)

OUT = ROOT / "animation.mp4"
FPS = 24
WIDTH, HEIGHT = 2560, 960
INTRO_SECONDS = 5.0
FADE_FRAMES = 12  # half a second: intro dims out, first city image dims in
CITY_HOLD_FRAMES = 36  # 1.5 seconds at 24 fps for each numbered painting
DISSOLVE_FRAMES = 12  # half a second between consecutive city images
FINAL_SCENE_FRAMES = int(FPS * SCENE_SECONDS)
CITY_FILES = [
    "01-moon-over-the-sleeping-city.avif",
    "02-one-window-lit.avif",
    "03-flames-climb-the-pagoda.avif",
    "04-burning-from-within.avif",
    "05-columns-of-smoke.avif",
    "06-the-city-consumed.avif",
]


@dataclass
class CityFrame:
    name: str
    canvas: np.ndarray
    fire: np.ndarray
    glow: np.ndarray
    yy: np.ndarray
    xx: np.ndarray


def smoothstep(value: float) -> float:
    value = float(np.clip(value, 0.0, 1.0))
    return value * value * (3.0 - 2.0 * value)


def make_widescreen_side_fill(frame_rgb: np.ndarray) -> np.ndarray:
    """Prepare a subdued, blurred crop for the sides of a full 16:9 artwork."""
    in_h, in_w = frame_rgb.shape[:2]
    cover_scale = max(WIDTH / in_w, HEIGHT / in_h)
    cover_w, cover_h = round(in_w * cover_scale), round(in_h * cover_scale)
    cover = cv2.resize(frame_rgb, (cover_w, cover_h), interpolation=cv2.INTER_AREA)
    left = (cover_w - WIDTH) // 2
    top = (cover_h - HEIGHT) // 2
    background = cover[top:top + HEIGHT, left:left + WIDTH]
    background = cv2.GaussianBlur(background, (0, 0), sigmaX=36, sigmaY=36)
    return np.clip(background.astype(np.float32) * 0.34, 0, 255).astype(np.uint8)


def fit_intro_to_widescreen(
    frame_rgb: np.ndarray,
    side_fill: np.ndarray | None = None,
) -> np.ndarray:
    """Keep the complete 16:9 frame centered over a blurred-color side fill."""
    in_h, in_w = frame_rgb.shape[:2]
    background = make_widescreen_side_fill(frame_rgb) if side_fill is None else side_fill.copy()
    fg_h = HEIGHT
    fg_w = round(in_w * fg_h / in_h)
    foreground = cv2.resize(frame_rgb, (fg_w, fg_h), interpolation=cv2.INTER_AREA)
    x = (WIDTH - fg_w) // 2
    background[:, x:x + fg_w] = foreground
    return background


def load_city(path: Path) -> CityFrame:
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)
    h, w = rgb.shape[:2]
    r, g, b = [rgb[:, :, c].astype(np.float32) for c in range(3)]
    yy0, xx0 = np.mgrid[0:h, 0:w].astype(np.float32)

    # Find the fire already painted into each illustration. The red moon is
    # deliberately excluded so only city fires/windows flicker.
    raw_fire = (
        (r > 90)
        & (r > g * 1.06)
        & (g > b * 1.12)
        & (g > 32)
        & (yy0 > 90)
    ).astype(np.uint8)
    moon_cut = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(moon_cut, (920, 190), (190, 170), 0, 0, 360, 255, -1, cv2.LINE_AA)
    raw_fire[moon_cut > 0] = 0
    raw_float = raw_fire.astype(np.float32)
    fire = np.clip(cv2.GaussianBlur(raw_float, (0, 0), sigmaX=1.4), 0.0, 1.0)
    glow = np.clip(cv2.GaussianBlur(raw_float, (0, 0), sigmaX=20.0), 0.0, 1.0)

    target_h = round(h * WIDTH / w)
    resized = cv2.resize(rgb, (WIDTH, target_h), interpolation=cv2.INTER_LANCZOS4)
    fire = cv2.resize(fire, (WIDTH, target_h), interpolation=cv2.INTER_LINEAR)
    glow = cv2.resize(glow, (WIDTH, target_h), interpolation=cv2.INTER_LINEAR)
    y = max(0, (HEIGHT - target_h) // 2)
    if target_h > HEIGHT:
        crop_top = (target_h - HEIGHT) // 2
        resized = resized[crop_top:crop_top + HEIGHT]
        fire = fire[crop_top:crop_top + HEIGHT]
        glow = glow[crop_top:crop_top + HEIGHT]
        y = 0
        target_h = HEIGHT

    canvas = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    fire_canvas = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
    glow_canvas = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
    canvas[y:y + target_h] = resized
    fire_canvas[y:y + target_h] = fire
    glow_canvas[y:y + target_h] = glow
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    active = int(np.count_nonzero(fire_canvas > 0.2))
    print(f"{path.name}: painted-fire mask {100 * active / (HEIGHT * WIDTH):.1f}%")
    return CityFrame(path.name, canvas, fire_canvas, glow_canvas, yy, xx)


def animate_city(city: CityFrame, time_s: float) -> np.ndarray:
    """Add a small heat shimmer and light pulse to the existing painted flames."""
    phase = 2.0 * math.pi * 2.6 * time_s
    spatial = city.xx * 0.018 + city.yy * 0.033
    flicker = 0.5 + 0.5 * np.sin(phase + spatial)
    second = 0.5 + 0.5 * np.sin(phase * 1.73 - city.xx * 0.009 + city.yy * 0.021)

    dx = city.glow * (1.4 * np.sin(phase + city.yy * 0.025))
    dy = city.glow * (1.8 * np.sin(phase * 0.83 + city.xx * 0.014))
    map_x = np.clip(city.xx - dx, 0, WIDTH - 1).astype(np.float32)
    map_y = np.clip(city.yy - dy, 0, HEIGHT - 1).astype(np.float32)
    warped = cv2.remap(city.canvas, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    alpha = np.clip(city.fire * 0.48 + city.glow * 0.10, 0.0, 0.62)[:, :, None]
    frame = city.canvas.astype(np.float32) * (1.0 - alpha) + warped.astype(np.float32) * alpha

    pulse = (0.10 + 0.17 * flicker + 0.08 * second) * city.fire + (0.025 + 0.04 * second) * city.glow
    frame[:, :, 0] += 48.0 * pulse
    frame[:, :, 1] += 16.0 * pulse
    frame[:, :, 2] += 3.0 * pulse
    return np.clip(frame, 0, 255).astype(np.uint8)


def write_bgr(pipe, frame_rgb: np.ndarray) -> None:
    pipe.write(cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR).tobytes())


def assemble(output: Path = OUT) -> None:
    cv2.setNumThreads(2)
    for filename in (*CITY_FILES, *SCENE_FILES):
        if not (ROOT / filename).is_file():
            raise FileNotFoundError(ROOT / filename)

    # Rebuild the actual frame-35 motion pass so this script is reproducible.
    intro_path = Path(tempfile.gettempdir()) / "miu-frame35-intro.mp4"
    write_animation(intro_path)
    intro = cv2.VideoCapture(str(intro_path))
    expected_intro_frames = int(FPS * INTRO_SECONDS)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "bgr24", "-video_size", f"{WIDTH}x{HEIGHT}",
        "-framerate", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
        "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(output),
    ]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert encoder.stdin is not None
    total_frames = 0
    try:
        for index in range(expected_intro_frames):
            ok, bgr = intro.read()
            if not ok:
                raise RuntimeError(f"Could not decode intro frame {index}")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frame = fit_intro_to_widescreen(rgb)
            if index >= expected_intro_frames - FADE_FRAMES:
                progress = (index - (expected_intro_frames - FADE_FRAMES) + 1) / FADE_FRAMES
                frame = np.clip(frame.astype(np.float32) * (1.0 - smoothstep(progress)), 0, 255).astype(np.uint8)
            write_bgr(encoder.stdin, frame)
            total_frames += 1
            if index % 24 == 0:
                print(f"Frame-35 intro {index + 1}/{expected_intro_frames}")
        intro.release()

        cities = [load_city(ROOT / filename) for filename in CITY_FILES]
        global_time = total_frames / FPS

        # Fade the red-moon city in from the dimmed frame 35.
        for index in range(FADE_FRAMES):
            progress = smoothstep((index + 1) / FADE_FRAMES)
            frame = animate_city(cities[0], global_time)  # time remains continuous
            frame = np.clip(frame.astype(np.float32) * progress, 0, 255).astype(np.uint8)
            write_bgr(encoder.stdin, frame)
            total_frames += 1
            global_time = total_frames / FPS

        for index in range(CITY_HOLD_FRAMES):
            write_bgr(encoder.stdin, animate_city(cities[0], global_time))
            total_frames += 1
            global_time = total_frames / FPS

        # The original six artworks are linked in filename-number order. Each
        # dissolve lets the amount of visible fire grow with the source art.
        for city_index in range(1, len(cities)):
            previous = cities[city_index - 1]
            current = cities[city_index]
            for step in range(DISSOLVE_FRAMES):
                amount = smoothstep((step + 1) / DISSOLVE_FRAMES)
                frame_a = animate_city(previous, global_time)
                frame_b = animate_city(current, global_time)
                frame = np.clip(
                    frame_a.astype(np.float32) * (1.0 - amount) + frame_b.astype(np.float32) * amount,
                    0, 255,
                ).astype(np.uint8)
                write_bgr(encoder.stdin, frame)
                total_frames += 1
                global_time = total_frames / FPS
            for _ in range(CITY_HOLD_FRAMES):
                write_bgr(encoder.stdin, animate_city(current, global_time))
                total_frames += 1
                global_time = total_frames / FPS
            print(f"City-fire artwork {city_index + 1:02d}/06")

        # Continue with the user's exact 07 and 08 paintings. Image 07 follows
        # 06 immediately; image 08 is an intentional hard cut, as requested.
        # Preserve each full 16:9 composition in the 2.67:1 video canvas by
        # centering it over the same blurred-color side fill used for frame 35.
        for scene_index, filename in enumerate(SCENE_FILES, start=7):
            scene = build_scene(ROOT / filename)
            side_fill = make_widescreen_side_fill(scene.base)
            for frame_index in range(FINAL_SCENE_FRAMES):
                source_frame = animate_scene(scene, frame_index / FPS)
                frame = fit_intro_to_widescreen(source_frame, side_fill)
                write_bgr(encoder.stdin, frame)
                total_frames += 1
            print(f"Final animated artwork {scene_index:02d}/08 ({filename})")

        encoder.stdin.close()
    except BaseException:
        intro.release()
        encoder.kill()
        raise
    return_code = encoder.wait()
    if return_code:
        raise RuntimeError(f"FFmpeg exited with code {return_code}")
    print(f"Wrote {output}: {total_frames} frames, {total_frames / FPS:.2f}s, {WIDTH}x{HEIGHT}, {FPS}fps")
    print(f"File size: {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    assemble()
