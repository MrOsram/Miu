#!/usr/bin/env python3
"""Animate the two final user-supplied city scenes with restrained local warps.

The source artwork is never replaced: only the girl's long ponytail, the hanging
banner, and selected smoke/cloud regions are gently displaced with OpenCV.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FPS = 24
SCENE_SECONDS = 4.0
SCENE_FILES = (
    "07-13-burning-city-companions.webp",
    "08-05-burning-castle.webp",
)


@dataclass
class FinalScene:
    name: str
    base: np.ndarray
    hair: np.ndarray
    flag: np.ndarray
    clouds: np.ndarray
    xx: np.ndarray
    yy: np.ndarray
    hair_root_x: float
    flag_root_y: float


def polygon_mask(height: int, width: int, points: list[tuple[int, int]]) -> np.ndarray:
    mask = np.zeros((height, width), dtype=np.uint8)
    cv2.fillPoly(mask, [np.asarray(points, dtype=np.int32)], 255)
    return mask.astype(np.float32) / 255.0


def combine_polygons(
    height: int,
    width: int,
    polygons: list[list[tuple[int, int]]],
) -> np.ndarray:
    mask = np.zeros((height, width), dtype=np.uint8)
    for points in polygons:
        cv2.fillPoly(mask, [np.asarray(points, dtype=np.int32)], 255)
    return mask.astype(np.float32) / 255.0


def feather(mask: np.ndarray, sigma: float) -> np.ndarray:
    return np.clip(cv2.GaussianBlur(mask, (0, 0), sigmaX=sigma, sigmaY=sigma), 0.0, 1.0)


def build_scene(path: Path) -> FinalScene:
    image = Image.open(path).convert("RGB")
    base = np.asarray(image, dtype=np.uint8)
    height, width = base.shape[:2]
    xx, yy = np.meshgrid(
        np.arange(width, dtype=np.float32),
        np.arange(height, dtype=np.float32),
    )

    if path.name == SCENE_FILES[0]:
        # Separate ribbons along the girl's already-painted ponytail. Their
        # fixed roots meet near her head; the left-hand tips are free to sway.
        hair_polygons = [
            [
                (438, 350), (423, 329), (402, 318), (375, 313), (348, 318),
                (321, 328), (291, 341), (261, 354), (228, 370), (196, 383),
                (160, 396), (123, 410), (88, 424), (53, 437), (18, 452),
                (0, 464), (0, 491), (37, 479), (74, 466), (112, 454),
                (149, 442), (186, 430), (221, 415), (257, 402), (293, 388),
                (330, 375), (367, 362), (402, 352),
            ],
            [
                (438, 361), (409, 365), (378, 377), (345, 393), (312, 410),
                (278, 428), (244, 446), (209, 463), (173, 482), (138, 500),
                (102, 518), (65, 537), (30, 557), (0, 573), (0, 599),
                (34, 583), (71, 567), (108, 550), (145, 534), (181, 516),
                (218, 498), (252, 480), (286, 461), (320, 440), (351, 419),
                (382, 399), (412, 379), (435, 371),
            ],
            [
                (420, 382), (399, 405), (375, 424), (349, 445), (323, 466),
                (295, 486), (265, 507), (235, 527), (204, 548), (172, 570),
                (144, 594), (115, 620), (90, 652), (66, 681), (38, 700),
                (18, 685), (0, 658), (0, 627), (19, 600), (43, 577),
                (72, 555), (99, 534), (130, 514), (160, 494), (191, 474),
                (224, 454), (256, 435), (291, 416), (325, 399), (361, 385),
                (392, 375),
            ],
        ]
        flag_polygon = [
            (336, 151), (389, 166), (388, 195), (376, 237), (359, 279),
            (348, 303), (338, 274), (333, 237), (328, 198),
        ]
        cloud_polygons = [
            [
                (445, 0), (596, 0), (616, 35), (568, 68), (543, 104),
                (534, 145), (508, 181), (478, 221), (449, 253), (419, 267),
                (399, 239), (416, 204), (401, 172), (418, 136), (407, 99),
                (429, 60),
            ],
            [
                (702, 0), (1175, 0), (1204, 40), (1171, 74), (1143, 99),
                (1114, 127), (1075, 151), (1041, 141), (1008, 163),
                (976, 146), (944, 170), (912, 150), (879, 164), (847, 140),
                (815, 158), (784, 133), (752, 139), (723, 111), (704, 82),
            ],
        ]
        hair_root_x, flag_root_y = 438.0, 153.0
    elif path.name == SCENE_FILES[1]:
        hair_polygons = [
            [
                (505, 352), (485, 327), (458, 313), (430, 313), (400, 320),
                (370, 333), (340, 347), (309, 362), (277, 377), (244, 392),
                (210, 407), (176, 423), (140, 438), (104, 454), (66, 472),
                (28, 491), (0, 507), (0, 533), (39, 522), (77, 508),
                (115, 495), (153, 481), (191, 467), (228, 451), (264, 435),
                (299, 419), (333, 402), (368, 385), (402, 370), (437, 358),
                (472, 351),
            ],
            [
                (507, 365), (478, 370), (445, 382), (411, 397), (376, 414),
                (341, 432), (306, 450), (270, 470), (235, 489), (199, 509),
                (162, 531), (127, 555), (94, 581), (65, 612), (39, 649),
                (13, 683), (0, 664), (0, 625), (21, 594), (47, 565),
                (76, 540), (107, 517), (138, 497), (171, 478), (205, 459),
                (240, 441), (276, 422), (311, 405), (347, 390), (383, 378),
                (418, 368), (457, 360), (488, 357),
            ],
        ]
        flag_polygon = [
            (336, 148), (393, 170), (389, 199), (377, 238), (359, 278),
            (348, 299), (338, 271), (333, 234), (328, 195),
        ]
        cloud_polygons = [
            [
                (447, 0), (596, 0), (616, 35), (568, 68), (543, 104),
                (534, 145), (508, 181), (478, 221), (449, 253), (419, 267),
                (399, 239), (416, 204), (401, 172), (418, 136), (407, 99),
                (429, 60),
            ],
            [
                (702, 0), (1175, 0), (1204, 40), (1171, 74), (1143, 99),
                (1114, 127), (1075, 151), (1041, 141), (1008, 163),
                (976, 146), (944, 170), (912, 150), (879, 164), (847, 140),
                (815, 158), (784, 133), (752, 139), (723, 111), (704, 82),
            ],
        ]
        hair_root_x, flag_root_y = 505.0, 150.0
    else:
        raise ValueError(f"Unknown final scene: {path.name}")

    hair = feather(combine_polygons(height, width, hair_polygons), 2.0)
    flag = feather(polygon_mask(height, width, flag_polygon), 1.5)
    clouds_raw = combine_polygons(height, width, cloud_polygons)

    # Preserve the red moon and all faces/foreground silhouettes. The polygons
    # already stop above the characters; these cut-outs soften their boundaries.
    moon = np.zeros((height, width), dtype=np.uint8)
    cv2.ellipse(moon, (620, 125), (116, 111), 0, 0, 360, 255, -1, cv2.LINE_AA)
    clouds_raw *= 1.0 - moon.astype(np.float32) / 255.0
    clouds_raw *= 1.0 - polygon_mask(height, width, [
        (0, 0), (441, 0), (435, 48), (406, 79), (378, 97),
        (344, 127), (300, 116), (257, 93), (223, 73), (199, 0),
    ])
    if path.name == SCENE_FILES[0]:
        # Keep the few hair spikes at the top of the boy's head crisp.
        clouds_raw *= 1.0 - polygon_mask(height, width, [
            (770, 145), (814, 150), (850, 150), (885, 153), (922, 155),
            (955, 164), (991, 175), (1024, 191), (1052, 217), (1072, 263),
            (1074, 330), (1038, 351), (989, 307), (947, 282), (902, 262),
            (858, 246), (819, 224), (787, 202),
        ])
    luma = cv2.cvtColor(base, cv2.COLOR_RGB2GRAY).astype(np.float32)
    cloud_tone = np.clip((luma - 12.0) / 32.0, 0.0, 1.0)
    cloud_tone = cloud_tone * cloud_tone * (3.0 - 2.0 * cloud_tone)
    clouds_raw *= cloud_tone
    clouds = feather(clouds_raw, 4.5)

    hair_active = int(np.count_nonzero(hair > 0.2))
    flag_active = int(np.count_nonzero(flag > 0.2))
    cloud_active = int(np.count_nonzero(clouds > 0.2))
    print(
        f"{path.name}: motion masks — hair {hair_active:,}, "
        f"flag {flag_active:,}, clouds {cloud_active:,} pixels"
    )
    return FinalScene(path.name, base, hair, flag, clouds, xx, yy, hair_root_x, flag_root_y)


def animate_scene(scene: FinalScene, time_s: float) -> np.ndarray:
    if time_s <= 0.0:
        return scene.base.copy()

    xx, yy = scene.xx, scene.yy
    phase = 2.0 * math.pi * time_s / SCENE_SECONDS

    # The ponytail roots stay fixed; wind ripples become stronger toward the
    # long, free ends pointing left. Small, irregular harmonics avoid rigid sway.
    hair_weight = np.clip((scene.hair_root_x - xx) / scene.hair_root_x, 0.0, 1.0) ** 1.15
    hair_wave = np.sin(phase - xx * 0.019 + yy * 0.012)
    hair_wave2 = np.sin(phase * 1.7 - xx * 0.031 + yy * 0.007)
    hair_dx = scene.hair * hair_weight * (18.0 * hair_wave + 4.2 * hair_wave2)
    hair_dy = scene.hair * hair_weight * (11.0 * hair_wave + 2.7 * hair_wave2)

    flag_weight = np.clip((yy - scene.flag_root_y) / 150.0, 0.0, 1.0)
    flag_wave = np.sin(phase * 1.2 + (yy - scene.flag_root_y) * 0.045 + xx * 0.014)
    flag_dx = scene.flag * flag_weight * (11.0 * flag_wave + 2.5 * np.sin(phase * 2.0 + yy * 0.024))
    flag_dy = scene.flag * flag_weight * (3.0 * np.sin(phase * 1.2 + yy * 0.045 + xx * 0.014))

    # Slow, broad drift in the painted smoke above the burning city.
    cloud_phase = 2.0 * math.pi * time_s / 6.4
    cloud_dx = scene.clouds * (
        12.5 * np.sin(cloud_phase + yy * 0.014)
        + 4.0 * np.sin(cloud_phase * 1.35 + xx * 0.004)
    )
    cloud_dy = scene.clouds * 3.5 * np.sin(cloud_phase + xx * 0.003)

    dx = hair_dx + flag_dx + cloud_dx
    dy = hair_dy + flag_dy + cloud_dy
    height, width = scene.base.shape[:2]
    map_x = np.clip(xx - dx, 0, width - 1).astype(np.float32)
    map_y = np.clip(yy - dy, 0, height - 1).astype(np.float32)
    warped = cv2.remap(
        scene.base,
        map_x,
        map_y,
        interpolation=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    alpha = np.maximum.reduce((scene.hair, scene.flag, scene.clouds))[:, :, None]
    mixed = scene.base.astype(np.float32) * (1.0 - alpha) + warped.astype(np.float32) * alpha
    return np.clip(mixed, 0, 255).astype(np.uint8)


def debug_mask_preview(scene: FinalScene, output: Path) -> None:
    """Save a temporary colored mask overlay for manual region inspection."""
    overlay = scene.base.astype(np.float32)
    for mask, color in (
        (scene.hair, np.asarray((45, 220, 80), dtype=np.float32)),
        (scene.flag, np.asarray((60, 160, 255), dtype=np.float32)),
        (scene.clouds, np.asarray((70, 220, 240), dtype=np.float32)),
    ):
        alpha = (mask * 0.38)[:, :, None]
        overlay = overlay * (1.0 - alpha) + color[None, None, :] * alpha
    Image.fromarray(np.clip(overlay, 0, 255).astype(np.uint8)).save(output)
