import math
import random
from typing import Dict, List, Optional, Tuple

import pygame

from township.theme import COLORS, draw_icon, get_font, text

TILE_W = 96
TILE_H = 48

_SHADOW_CACHE: Dict[Tuple[int, int], pygame.Surface] = {}
_GLOW_CACHE: Dict[Tuple[int, int, Tuple[int, int, int], int], pygame.Surface] = {}


def scale_color(color: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    return (
        max(0, min(255, int(color[0] * factor))),
        max(0, min(255, int(color[1] * factor))),
        max(0, min(255, int(color[2] * factor))),
    )


def mix_color(a: Tuple[int, int, int], b: Tuple[int, int, int], ratio: float) -> Tuple[int, int, int]:
    ratio = max(0.0, min(1.0, ratio))
    return (
        int(a[0] + (b[0] - a[0]) * ratio),
        int(a[1] + (b[1] - a[1]) * ratio),
        int(a[2] + (b[2] - a[2]) * ratio),
    )


def diamond(cx: float, cy: float, width: float, height: float) -> List[Tuple[int, int]]:
    return [
        (int(cx), int(cy - height / 2)),
        (int(cx + width / 2), int(cy)),
        (int(cx), int(cy + height / 2)),
        (int(cx - width / 2), int(cy)),
    ]


def blob_shadow(surface: pygame.Surface, x: float, y: float, width: float, height: float, alpha: int = 70) -> None:
    w = max(2, int(width))
    h = max(2, int(height))
    key = (w, h)
    shadow = _SHADOW_CACHE.get(key)
    if shadow is None:
        shadow = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (30, 48, 30, alpha), shadow.get_rect())
        _SHADOW_CACHE[key] = shadow
    surface.blit(shadow, (int(x - w / 2), int(y - h / 2)))


def glow(surface: pygame.Surface, x: float, y: float, radius: int, color: Tuple[int, int, int], alpha: int = 90) -> None:
    r = max(4, int(radius))
    key = (r, r, color, alpha)
    image = _GLOW_CACHE.get(key)
    if image is None:
        image = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        for index in range(6, 0, -1):
            layer = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            layer_radius = int(r * index / 6)
            pygame.draw.circle(layer, (color[0], color[1], color[2], int(alpha / 8)), (r, r), layer_radius)
            image.blit(layer, (0, 0))
        _GLOW_CACHE[key] = image
    surface.blit(image, (int(x - r), int(y - r)))


def draw_tile(surface: pygame.Surface, cx: float, cy: float, kind: str, scale: float, time: float, variant: int) -> None:
    width = TILE_W * scale
    height = TILE_H * scale
    points = diamond(cx, cy, width, height)
    if kind == "water":
        base = mix_color(COLORS["water"], COLORS["water_dark"], 0.12 + 0.08 * math.sin(time * 1.4 + variant))
        pygame.draw.polygon(surface, base, points)
        inner = diamond(cx, cy, width * 0.9, height * 0.9)
        pygame.draw.polygon(surface, scale_color(base, 1.08), inner, width=max(1, int(2 * scale)))
        for index in range(2):
            offset = math.sin(time * 2.0 + variant + index) * 8 * scale
            y = cy - height * 0.18 + index * height * 0.32
            pygame.draw.line(
                surface,
                (170, 225, 235),
                (int(cx - width * 0.28 + offset), int(y)),
                (int(cx + width * 0.2 + offset), int(y)),
                max(1, int(2 * scale)),
            )
        return
    if kind == "sand":
        base = scale_color(COLORS["sand"], 0.94 + variant % 4 * 0.02)
        pygame.draw.polygon(surface, base, points)
        pygame.draw.polygon(surface, scale_color(base, 1.05), diamond(cx, cy, width * 0.92, height * 0.92))
        for index in range(3):
            px = cx + math.cos(variant + index * 2.1) * width * 0.25
            py = cy + math.sin(variant + index * 1.7) * height * 0.22
            pygame.draw.circle(surface, scale_color(base, 0.88), (int(px), int(py)), max(1, int(2 * scale)))
        return
    if kind == "path":
        base = COLORS["path"] if variant % 2 == 0 else scale_color(COLORS["path"], 0.96)
        pygame.draw.polygon(surface, base, points)
        pygame.draw.polygon(surface, scale_color(base, 1.06), diamond(cx, cy, width * 0.94, height * 0.94))
        for index in range(4):
            px = cx + math.cos(variant * 1.7 + index * 2.4) * width * 0.28
            py = cy + math.sin(variant * 1.3 + index * 1.9) * height * 0.24
            pygame.draw.circle(surface, COLORS["path_dark"], (int(px), int(py)), max(1, int(2.2 * scale)))
        return
    if kind == "field":
        base = COLORS["soil"]
        pygame.draw.polygon(surface, base, points)
        for row in range(3):
            y = cy - height * 0.2 + row * height * 0.2
            pygame.draw.line(
                surface,
                COLORS["soil_dark"],
                (int(cx - width * 0.28), int(y)),
                (int(cx + width * 0.28), int(y)),
                max(1, int(3 * scale)),
            )
        return
    base = COLORS["grass"]
    if variant % 5 == 0:
        base = COLORS["grass_light"]
    elif variant % 7 == 0:
        base = scale_color(COLORS["grass"], 0.92)
    pygame.draw.polygon(surface, base, points)
    pygame.draw.polygon(surface, scale_color(base, 1.045), diamond(cx, cy, width * 0.95, height * 0.95))
    tufts = 2 + variant % 3
    for index in range(tufts):
        px = cx + math.cos(variant * 2.3 + index * 2.5) * width * 0.28
        py = cy + math.sin(variant * 1.9 + index * 2.1) * height * 0.25
        color = COLORS["grass_dark"] if index % 2 == 0 else COLORS["grass_light"]
        pygame.draw.line(surface, color, (int(px), int(py)), (int(px - 2 * scale), int(py - 5 * scale)), max(1, int(1.5 * scale)))
        pygame.draw.line(surface, color, (int(px), int(py)), (int(px + 3 * scale), int(py - 4 * scale)), max(1, int(1.5 * scale)))


def draw_island(surface: pygame.Surface, project, size: int, scale: float, time: float) -> None:
    corners = [project(0, 0), project(size, 0), project(size, size), project(0, size)]
    center_x = sum(point[0] for point in corners) / 4.0
    center_y = sum(point[1] for point in corners) / 4.0
    def expanded(factor_x: float, factor_y: float):
        return [
            (int(center_x + (point[0] - center_x) * factor_x), int(center_y + (point[1] - center_y) * factor_y))
            for point in corners
        ]
    water_ring = expanded(1.24, 1.30)
    sand_ring = expanded(1.11, 1.16)
    rock_ring = expanded(1.05, 1.08)
    pygame.draw.polygon(surface, COLORS["water_dark"], water_ring)
    pygame.draw.polygon(surface, scale_color(COLORS["sand"], 0.9), sand_ring)
    pygame.draw.polygon(surface, COLORS["sand"], rock_ring)
    pygame.draw.polygon(surface, COLORS["grass_dark"], expanded(1.0, 1.0))
    pygame.draw.lines(surface, scale_color(COLORS["sand"], 0.8), True, water_ring, max(2, int(3 * scale)))


def draw_tree(surface: pygame.Surface, x: float, y: float, scale: float, time: float, variant: int) -> None:
    sway = math.sin(time * 1.3 + variant * 0.8) * 2.2 * scale
    blob_shadow(surface, x + 2 * scale, y + 2 * scale, 64 * scale, 24 * scale)
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 7 * scale), int(y - 42 * scale), int(14 * scale), int(48 * scale)), border_radius=max(2, int(3 * scale)))
    pygame.draw.rect(surface, COLORS["wood"], (int(x - 5 * scale), int(y - 42 * scale), int(8 * scale), int(44 * scale)), border_radius=max(2, int(3 * scale)))
    base_color = COLORS["green_dark"] if variant % 2 == 0 else scale_color(COLORS["green"], 0.9)
    light_color = COLORS["green_light"] if variant % 3 == 0 else COLORS["green"]
    layers = [(-70, 0.86), (-52, 1.0), (-34, 0.8)]
    for offset, factor in layers:
        radius_x = 36 * scale * factor
        radius_y = 26 * scale * factor
        cx = x + sway * (1.0 + offset / -90)
        cy = y + offset * scale
        pygame.draw.ellipse(surface, base_color, (int(cx - radius_x), int(cy - radius_y), int(radius_x * 2), int(radius_y * 2)))
    pygame.draw.ellipse(surface, light_color, (int(x - 28 * scale + sway), int(y - 86 * scale), int(34 * scale), int(23 * scale)))
    pygame.draw.ellipse(surface, scale_color(load_light(), 1.0), (int(x - 4 * scale + sway), int(y - 80 * scale), int(26 * scale), int(18 * scale)))
    pygame.draw.circle(surface, COLORS["red"], (int(x + 12 * scale + sway), int(y - 62 * scale)), max(1, int(3 * scale)))


def load_light() -> Tuple[int, int, int]:
    return scale_color(COLORS["green_light"], 1.04)


def draw_rock(surface: pygame.Surface, x: float, y: float, scale: float, variant: int) -> None:
    blob_shadow(surface, x, y + 2 * scale, 38 * scale, 14 * scale, 55)
    base = (126, 132, 126) if variant % 2 == 0 else (145, 143, 132)
    pygame.draw.polygon(
        surface,
        scale_color(base, 0.8),
        [(int(x - 18 * scale), int(y)), (int(x - 8 * scale), int(y - 20 * scale)), (int(x + 10 * scale), int(y - 18 * scale)), (int(x + 20 * scale), int(y + 1 * scale)), (int(x + 4 * scale), int(y + 8 * scale))],
    )
    pygame.draw.polygon(
        surface,
        base,
        [(int(x - 12 * scale), int(y - 3 * scale)), (int(x - 6 * scale), int(y - 16 * scale)), (int(x + 8 * scale), int(y - 14 * scale)), (int(x + 13 * scale), int(y - 2 * scale)), (int(x + 2 * scale), int(y + 4 * scale))],
    )
    pygame.draw.line(surface, scale_color(base, 1.12), (int(x - 5 * scale), int(y - 12 * scale)), (int(x + 5 * scale), int(y - 10 * scale)), max(1, int(2 * scale)))


def draw_flowers(surface: pygame.Surface, x: float, y: float, scale: float, variant: int, time: float) -> None:
    palette = [COLORS["pink"], COLORS["gold_light"], COLORS["white"], COLORS["purple"]]
    for index in range(3):
        angle = variant * 1.7 + index * 2.1
        px = x + math.cos(angle) * 14 * scale
        py = y + math.sin(angle) * 8 * scale
        sway = math.sin(time * 2 + index) * 1.2 * scale
        pygame.draw.line(surface, COLORS["green_dark"], (int(px), int(py)), (int(px + sway), int(py - 9 * scale)), max(1, int(1.5 * scale)))
        pygame.draw.circle(surface, palette[(variant + index) % len(palette)], (int(px + sway), int(py - 10 * scale)), max(1, int(3 * scale)))
        pygame.draw.circle(surface, COLORS["gold"], (int(px + sway), int(py - 10 * scale)), max(1, int(1.2 * scale)))


def draw_fence(surface: pygame.Surface, x1: float, y1: float, x2: float, y2: float, scale: float) -> None:
    pygame.draw.line(surface, COLORS["wood_dark"], (int(x1), int(y1 - 20 * scale)), (int(x2), int(y2 - 20 * scale)), max(2, int(3 * scale)))
    pygame.draw.line(surface, COLORS["wood"], (int(x1), int(y1 - 18 * scale)), (int(x2), int(y2 - 18 * scale)), max(1, int(2 * scale)))
    for point in ((x1, y1), (x2, y2)):
        pygame.draw.rect(surface, COLORS["wood_dark"], (int(point[0] - 3 * scale), int(point[1] - 24 * scale), int(6 * scale), int(28 * scale)), border_radius=max(1, int(2 * scale)))
        pygame.draw.rect(surface, COLORS["wood"], (int(point[0] - 1 * scale), int(point[1] - 23 * scale), int(4 * scale), int(25 * scale)), border_radius=max(1, int(2 * scale)))


def draw_plot(surface: pygame.Surface, x: float, y: float, scale: float, variant: int) -> None:
    width = TILE_W * 0.78 * scale
    height = TILE_H * 0.78 * scale
    points = diamond(x, y, width, height)
    pygame.draw.polygon(surface, COLORS["soil_dark"], points)
    inner = diamond(x, y + 2 * scale, width * 0.9, height * 0.86)
    pygame.draw.polygon(surface, COLORS["soil"], inner)
    for row in range(3):
        py = y - height * 0.16 + row * height * 0.16
        pygame.draw.line(surface, scale_color(COLORS["soil_dark"], 0.8), (int(x - width * 0.3), int(py)), (int(x + width * 0.3), int(py)), max(1, int(2 * scale)))
    for index in range(2):
        px = x - width * 0.22 + index * width * 0.4
        pygame.draw.circle(surface, scale_color(COLORS["soil"], 1.12), (int(px), int(y + 3 * scale)), max(1, int(2 * scale)))


def draw_crop(surface: pygame.Surface, x: float, y: float, scale: float, kind: str, stage: int, time: float, variant: int) -> None:
    sway = math.sin(time * 2.0 + variant * 1.1) * 2.2 * scale
    stage = max(0, min(3, stage))
    if stage == 0:
        pygame.draw.line(surface, COLORS["green_dark"], (int(x), int(y)), (int(x + sway * 0.3), int(y - 8 * scale)), max(1, int(2 * scale)))
        pygame.draw.ellipse(surface, COLORS["green_light"], (int(x - 4 * scale), int(y - 12 * scale), int(8 * scale), int(5 * scale)))
        return
    if kind == "wheat":
        count = 3 + stage
        for index in range(count):
            offset = (index - count / 2.0) * 5.5 * scale
            height = (14 + stage * 10) * scale
            stem_x = x + offset + sway * (0.5 + index * 0.06)
            pygame.draw.line(surface, COLORS["green_dark"], (int(x + offset), int(y + 4 * scale)), (int(stem_x), int(y - height)), max(1, int(2 * scale)))
            if stage >= 2:
                grain_color = COLORS["gold"] if stage >= 3 else COLORS["gold_light"]
                for grain in range(2 + stage):
                    gy = y - height + grain * 4.5 * scale
                    pygame.draw.ellipse(surface, grain_color, (int(stem_x - 2.5 * scale), int(gy), int(5 * scale), int(7 * scale)))
            else:
                pygame.draw.ellipse(surface, COLORS["green_light"], (int(stem_x - 3 * scale), int(y - height - 2 * scale), int(6 * scale), int(5 * scale)))
    elif kind == "carrot":
        leaf_count = 3 + stage
        for index in range(leaf_count):
            angle = -0.9 + index * (1.8 / max(1, leaf_count - 1))
            length = (12 + stage * 7) * scale
            lx = x + math.sin(angle) * length * 0.7 + sway
            ly = y - 4 * scale - math.cos(angle) * length
            pygame.draw.line(surface, COLORS["green_dark"], (int(x), int(y + 2 * scale)), (int(lx), int(ly)), max(1, int(2 * scale)))
            pygame.draw.ellipse(surface, COLORS["green"], (int(lx - 3 * scale), int(ly - 4 * scale), int(7 * scale), int(5 * scale)))
        if stage >= 3:
            pygame.draw.polygon(surface, COLORS["orange"], [(int(x - 5 * scale), int(y)), (int(x + 5 * scale), int(y)), (int(x), int(y + 13 * scale))])
    else:
        height = (16 + stage * 12) * scale
        pygame.draw.line(surface, COLORS["green_dark"], (int(x), int(y + 2 * scale)), (int(x + sway * 0.5), int(y - height)), max(2, int(3 * scale)))
        for index in range(2 + stage):
            side = -1 if index % 2 == 0 else 1
            leaf_y = y - height * (0.35 + index * 0.12)
            pygame.draw.ellipse(
                surface,
                COLORS["green"],
                (int(x + side * 8 * scale - 6 * scale), int(leaf_y), int(14 * scale), int(7 * scale)),
            )
        if stage >= 2:
            cobs = 1 if stage == 2 else 2
            for index in range(cobs):
                side = -1 if index == 0 else 1
                pygame.draw.ellipse(surface, COLORS["gold"], (int(x + side * 7 * scale - 4 * scale), int(y - height * 0.7), int(9 * scale), int(18 * scale)))
                for line_index in range(3):
                    pygame.draw.line(surface, COLORS["gold_dark"], (int(x + side * 7 * scale - 2 * scale + line_index * 2 * scale), int(y - height * 0.68)), (int(x + side * 7 * scale - 2 * scale + line_index * 2 * scale), int(y - height * 0.68 + 14 * scale)), max(1, int(1 * scale)))


def draw_character(
    surface: pygame.Surface,
    x: float,
    y: float,
    scale: float,
    moving: bool,
    phase: float,
    facing: str,
    variant: int = 0,
    carrying: Optional[str] = None,
) -> None:
    bob = abs(math.sin(phase * 2.0)) * 2.2 * scale if moving else math.sin(phase * 0.8) * 0.8 * scale
    swing = math.sin(phase * 2.0) * (5.0 if moving else 0.8) * scale
    blob_shadow(surface, x, y + 3 * scale, 36 * scale, 12 * scale, 65)
    leg_color = COLORS["denim"] if variant % 2 == 0 else (105, 82, 62)
    leg_y = y - 14 * scale + bob
    pygame.draw.rect(surface, leg_color, (int(x - 9 * scale), int(leg_y), int(7 * scale), int(14 * scale)), border_radius=max(1, int(2 * scale)))
    pygame.draw.rect(surface, scale_color(leg_color, 0.86), (int(x + 2 * scale), int(leg_y), int(7 * scale), int(14 * scale)), border_radius=max(1, int(2 * scale)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x - 10 * scale + swing * 0.35), int(y - 3 * scale), int(8 * scale), int(5 * scale)), border_radius=max(1, int(2 * scale)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x + 2 * scale - swing * 0.35), int(y - 3 * scale), int(8 * scale), int(5 * scale)), border_radius=max(1, int(2 * scale)))
    shirt = COLORS["teal"] if variant % 3 == 0 else (COLORS["orange"] if variant % 3 == 1 else COLORS["purple"])
    body = pygame.Rect(0, 0, int(26 * scale), int(24 * scale))
    body.center = (int(x), int(y - 28 * scale + bob))
    pygame.draw.rect(surface, shirt, body, border_radius=max(3, int(7 * scale)))
    pygame.draw.rect(surface, scale_color(shirt, 0.84), body, width=max(1, int(2 * scale)), border_radius=max(3, int(7 * scale)))
    pygame.draw.rect(surface, COLORS["cream_dark"], (body.x + 2, body.y + 2, body.w - 4, max(2, int(5 * scale))), border_radius=max(1, int(3 * scale)))
    arm_color = COLORS["skin"]
    arm_swing = math.sin(phase * 2.0 + math.pi) * (3.0 if moving else 0.6) * scale
    pygame.draw.line(surface, arm_color, (int(x - 13 * scale), int(y - 34 * scale + bob)), (int(x - 19 * scale), int(y - 24 * scale + bob + arm_swing)), max(3, int(5 * scale)))
    pygame.draw.line(surface, arm_color, (int(x + 13 * scale), int(y - 34 * scale + bob)), (int(x + 19 * scale), int(y - 24 * scale + bob - arm_swing)), max(3, int(5 * scale)))
    pygame.draw.circle(surface, arm_color, (int(x - 20 * scale), int(y - 23 * scale + bob + arm_swing)), max(2, int(3 * scale)))
    pygame.draw.circle(surface, arm_color, (int(x + 20 * scale), int(y - 23 * scale + bob - arm_swing)), max(2, int(3 * scale)))
    head_center = (int(x), int(y - 45 * scale + bob))
    pygame.draw.circle(surface, COLORS["skin"], head_center, max(5, int(11 * scale)))
    pygame.draw.circle(surface, COLORS["skin_dark"], (head_center[0] + int(4 * scale), head_center[1] + int(4 * scale)), max(2, int(7 * scale)))
    hair = COLORS["hair"] if variant % 2 == 0 else COLORS["hair_light"]
    pygame.draw.arc(surface, hair, (head_center[0] - int(12 * scale), head_center[1] - int(13 * scale), int(24 * scale), int(21 * scale)), 0.2, math.pi - 0.2, max(2, int(4 * scale)))
    pygame.draw.ellipse(surface, hair, (head_center[0] - int(10 * scale), head_center[1] - int(12 * scale), int(20 * scale), int(8 * scale)))
    eye_offset = 0
    if facing == "left":
        eye_offset = -2
    elif facing == "right":
        eye_offset = 2
    if facing != "up":
        eye_y = head_center[1] + int(2 * scale)
        pygame.draw.circle(surface, COLORS["ink"], (head_center[0] - int(3 * scale) + int(eye_offset * scale), eye_y), max(1, int(1.6 * scale)))
        pygame.draw.circle(surface, COLORS["ink"], (head_center[0] + int(4 * scale) + int(eye_offset * scale), eye_y), max(1, int(1.6 * scale)))
        pygame.draw.arc(surface, scale_color(COLORS["skin_dark"], 0.8), (head_center[0] - int(3 * scale), eye_y + int(2 * scale), int(7 * scale), int(4 * scale)), math.pi, math.pi * 2, max(1, int(1.2 * scale)))
    hat_color = COLORS["gold_light"] if variant % 2 == 0 else COLORS["cream_dark"]
    pygame.draw.ellipse(surface, hat_color, (head_center[0] - int(17 * scale), head_center[1] - int(10 * scale), int(34 * scale), int(10 * scale)))
    pygame.draw.ellipse(surface, scale_color(hat_color, 0.82), (head_center[0] - int(17 * scale), head_center[1] - int(10 * scale), int(34 * scale), int(10 * scale)), max(1, int(1.5 * scale)))
    pygame.draw.rect(surface, hat_color, (head_center[0] - int(9 * scale), head_center[1] - int(19 * scale), int(18 * scale), int(11 * scale)), border_radius=max(2, int(4 * scale)))
    pygame.draw.rect(surface, COLORS["red"], (head_center[0] - int(9 * scale), head_center[1] - int(12 * scale), int(18 * scale), max(2, int(4 * scale))), border_radius=max(1, int(2 * scale)))
    if carrying:
        draw_icon(surface, carrying, (int(x + 22 * scale), int(y - 30 * scale + bob)), int(18 * scale), COLORS["white"])


def draw_cow(surface: pygame.Surface, x: float, y: float, scale: float, time: float, ready: bool, variant: int) -> None:
    bob = math.sin(time * 1.6 + variant) * 1.3 * scale
    blob_shadow(surface, x, y + 2 * scale, 58 * scale, 18 * scale, 60)
    body = pygame.Rect(0, 0, int(50 * scale), int(30 * scale))
    body.center = (int(x), int(y - 25 * scale + bob))
    pygame.draw.ellipse(surface, COLORS["cream"], body)
    pygame.draw.ellipse(surface, COLORS["shadow_soft"], body, width=max(1, int(2 * scale)))
    for spot in ((-12, -4, 11, 9), (8, 1, 9, 7), (-2, 7, 7, 6)):
        pygame.draw.ellipse(surface, COLORS["hair_light"], (body.centerx + int(spot[0] * scale), body.centery + int(spot[1] * scale), int(spot[2] * scale), int(spot[3] * scale)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x - 17 * scale), int(y - 16 * scale), int(7 * scale), int(18 * scale)), border_radius=max(1, int(2 * scale)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x - 3 * scale), int(y - 15 * scale), int(7 * scale), int(18 * scale)), border_radius=max(1, int(2 * scale)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x + 10 * scale), int(y - 16 * scale), int(7 * scale), int(18 * scale)), border_radius=max(1, int(2 * scale)))
    head_x = x - 27 * scale
    head_y = y - 38 * scale + bob
    pygame.draw.ellipse(surface, COLORS["cream"], (int(head_x - 14 * scale), int(head_y - 11 * scale), int(28 * scale), int(24 * scale)))
    pygame.draw.ellipse(surface, COLORS["shadow_soft"], (int(head_x - 14 * scale), int(head_y - 11 * scale), int(28 * scale), int(24 * scale)), max(1, int(2 * scale)))
    pygame.draw.ellipse(surface, COLORS["pink"], (int(head_x - 10 * scale), int(head_y + 2 * scale), int(18 * scale), int(9 * scale)))
    pygame.draw.circle(surface, COLORS["ink"], (int(head_x - 4 * scale), int(head_y + 5 * scale)), max(1, int(1.5 * scale)))
    pygame.draw.circle(surface, COLORS["ink"], (int(head_x + 4 * scale), int(head_y + 5 * scale)), max(1, int(1.5 * scale)))
    pygame.draw.circle(surface, COLORS["ink"], (int(head_x - 6 * scale), int(head_y - 3 * scale)), max(1, int(2 * scale)))
    pygame.draw.circle(surface, COLORS["ink"], (int(head_x + 7 * scale), int(head_y - 3 * scale)), max(1, int(2 * scale)))
    pygame.draw.ellipse(surface, COLORS["cream_dark"], (int(head_x - 18 * scale), int(head_y - 13 * scale), int(8 * scale), int(6 * scale)))
    pygame.draw.ellipse(surface, COLORS["cream_dark"], (int(head_x + 10 * scale), int(head_y - 13 * scale), int(8 * scale), int(6 * scale)))
    pygame.draw.arc(surface, COLORS["gold"], (int(head_x - 9 * scale), int(head_y - 18 * scale), int(7 * scale), int(10 * scale)), 0, math.pi, max(1, int(2 * scale)))
    pygame.draw.arc(surface, COLORS["gold"], (int(head_x + 2 * scale), int(head_y - 18 * scale), int(7 * scale), int(10 * scale)), 0, math.pi, max(1, int(2 * scale)))
    tail_x = x + 26 * scale
    tail_y = y - 30 * scale + math.sin(time * 2 + variant) * 4 * scale
    pygame.draw.line(surface, COLORS["shadow_soft"], (int(x + 20 * scale), int(y - 28 * scale)), (int(tail_x), int(tail_y)), max(1, int(2 * scale)))
    pygame.draw.circle(surface, COLORS["shadow"], (int(tail_x), int(tail_y)), max(1, int(3 * scale)))
    if ready:
        draw_bubble(surface, x + 30 * scale, y - 62 * scale, "milk", scale, COLORS["blue"])


def draw_chicken(surface: pygame.Surface, x: float, y: float, scale: float, time: float, ready: bool, variant: int) -> None:
    bob = math.sin(time * 3 + variant) * 1.2 * scale
    blob_shadow(surface, x, y + 2 * scale, 28 * scale, 10 * scale, 55)
    body = pygame.Rect(0, 0, int(24 * scale), int(20 * scale))
    body.center = (int(x), int(y - 15 * scale + bob))
    pygame.draw.ellipse(surface, COLORS["white"], body)
    pygame.draw.ellipse(surface, COLORS["paper_dark"], body, width=max(1, int(1.5 * scale)))
    pygame.draw.circle(surface, COLORS["white"], (int(x + 9 * scale), int(y - 27 * scale + bob)), max(3, int(7 * scale)))
    pygame.draw.circle(surface, COLORS["red"], (int(x + 9 * scale), int(y - 33 * scale + bob)), max(1, int(3 * scale)))
    pygame.draw.polygon(surface, COLORS["gold"], [(int(x + 15 * scale), int(y - 27 * scale + bob)), (int(x + 21 * scale), int(y - 25 * scale + bob)), (int(x + 15 * scale), int(y - 23 * scale + bob))])
    pygame.draw.circle(surface, COLORS["ink"], (int(x + 11 * scale), int(y - 28 * scale + bob)), max(1, int(1.3 * scale)))
    pygame.draw.line(surface, COLORS["gold_dark"], (int(x - 4 * scale), int(y - 5 * scale)), (int(x - 6 * scale), int(y + 2 * scale)), max(1, int(2 * scale)))
    pygame.draw.line(surface, COLORS["gold_dark"], (int(x + 4 * scale), int(y - 5 * scale)), (int(x + 6 * scale), int(y + 2 * scale)), max(1, int(2 * scale)))
    if ready:
        draw_bubble(surface, x + 22 * scale, y - 48 * scale, "egg", scale, COLORS["gold"])


def draw_bubble(surface: pygame.Surface, x: float, y: float, icon: str, scale: float, color: Tuple[int, int, int]) -> None:
    width = 30 * scale
    height = 30 * scale
    rect = pygame.Rect(int(x - width / 2), int(y - height / 2), int(width), int(height))
    pygame.draw.ellipse(surface, COLORS["white"], rect)
    pygame.draw.ellipse(surface, color, rect, width=max(1, int(2 * scale)))
    pygame.draw.polygon(surface, COLORS["white"], [(int(x - 3 * scale), rect.bottom - 2), (int(x + 5 * scale), rect.bottom - 2), (int(x + 1 * scale), rect.bottom + 6 * scale)])
    draw_icon(surface, icon, rect.center, int(17 * scale), color)


def draw_dialogue_bubble(surface: pygame.Surface, x: float, y: float, scale: float, value: str) -> pygame.Rect:
    font = get_font(max(10, int(14 * scale)), True)
    width = max(90, min(int(260 * scale), font.size(value)[0] + int(28 * scale)))
    height = int(42 * scale)
    rect = pygame.Rect(int(x - width / 2), int(y - height), width, height)
    pygame.draw.rect(surface, COLORS["white"], rect, border_radius=max(6, int(12 * scale)))
    pygame.draw.rect(surface, COLORS["shadow_soft"], rect, width=max(1, int(2 * scale)), border_radius=max(6, int(12 * scale)))
    pygame.draw.polygon(surface, COLORS["white"], [(rect.centerx - int(6 * scale), rect.bottom - 1), (rect.centerx + int(6 * scale), rect.bottom - 1), (rect.centerx, rect.bottom + int(9 * scale))])
    text(surface, value, rect.center, max(10, int(14 * scale)), COLORS["ink"], bold=True, anchor="center")
    return rect


def draw_lighthouse_beam(surface: pygame.Surface, x: float, y: float, scale: float, time: float, strength: float = 1.0) -> None:
    """Sorot cahaya berputar; dipakai menara di peta dan efek saat ditekan."""
    strength = max(0.0, min(1.0, strength))
    if strength <= 0:
        return
    length = 150 * scale
    layer = pygame.Surface((int(length * 2 + 8), int(length + 8)), pygame.SRCALPHA)
    ox = int(length + 4)
    oy = int(length * 0.5 + 4)
    angle = time * 0.65
    for direction in (0.0, math.pi):
        heading = angle + direction
        ex = math.cos(heading) * length
        ey = math.sin(heading) * length * 0.45
        px = math.cos(heading + math.pi / 2) * 20 * scale
        py = math.sin(heading + math.pi / 2) * 20 * scale * 0.45
        pygame.draw.polygon(
            layer,
            (255, 240, 175, int(64 * strength)),
            [(ox, oy), (int(ox + ex + px), int(oy + ey + py)), (int(ox + ex - px), int(oy + ey - py))],
        )
    surface.blit(layer, (int(x - ox), int(y - oy)))


def draw_building(surface: pygame.Surface, kind: str, x: float, y: float, scale: float, time: float, ready: bool = False) -> None:
    if kind == "house":
        _draw_house(surface, x, y, scale, time)
    elif kind == "barn":
        _draw_barn(surface, x, y, scale, time)
    elif kind == "market":
        _draw_market(surface, x, y, scale, time)
    elif kind == "windmill":
        _draw_windmill(surface, x, y, scale, time)
    elif kind == "coop":
        _draw_coop(surface, x, y, scale, time)
    elif kind == "well":
        _draw_well(surface, x, y, scale, time)
    elif kind == "silo":
        _draw_silo(surface, x, y, scale, time)
    elif kind == "lighthouse":
        _draw_lighthouse(surface, x, y, scale, time)
    else:
        _draw_house(surface, x, y, scale, time)
    if ready:
        draw_bubble(surface, x + 54 * scale, y - 100 * scale, "check", scale, COLORS["green"])


def _wall(surface, points, color, border=COLORS["shadow"]):
    pygame.draw.polygon(surface, color, points)
    pygame.draw.lines(surface, border, True, points, 2)


def _draw_house(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 6 * s, y + 2 * s, 180 * s, 46 * s, 60)
    left = x - 72 * s
    right = x + 72 * s
    top = y - 104 * s
    bottom = y + 4 * s
    mid = x
    _wall(surface, [(left, bottom), (mid, bottom + 28 * s), (right, bottom), (right, top + 48 * s), (mid, top + 20 * s), (left, top + 48 * s)], COLORS["cream"], COLORS["shadow_soft"])
    pygame.draw.polygon(surface, scale_color(COLORS["cream"], 0.86), [(left, bottom), (mid, bottom + 28 * s), (mid, top + 20 * s), (left, top + 48 * s)])
    pygame.draw.polygon(surface, COLORS["cream"], [(mid, bottom + 28 * s), (right, bottom), (right, top + 48 * s), (mid, top + 20 * s)])
    pygame.draw.polygon(surface, COLORS["roof_red"], [(left - 12 * s, top + 50 * s), (mid, top - 18 * s), (right + 12 * s, top + 50 * s), (mid, top + 76 * s)])
    pygame.draw.polygon(surface, scale_color(COLORS["roof_red"], 0.8), [(left - 12 * s, top + 50 * s), (mid, top + 76 * s), (mid, top - 18 * s)])
    pygame.draw.lines(surface, COLORS["shadow"], True, [(left - 12 * s, top + 50 * s), (mid, top - 18 * s), (right + 12 * s, top + 50 * s), (mid, top + 76 * s)], max(2, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(mid - 14 * s), int(bottom - 4 * s), int(28 * s), int(34 * s)), border_radius=max(1, int(4 * s)))
    pygame.draw.rect(surface, COLORS["wood"], (int(mid - 11 * s), int(bottom - 1 * s), int(22 * s), int(28 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.circle(surface, COLORS["gold"], (int(mid + 7 * s), int(bottom + 13 * s)), max(1, int(2 * s)))
    for side in (-1, 1):
        wx = mid + side * 40 * s
        wy = top + 60 * s
        glow(surface, wx, wy, int(20 * s), COLORS["window"], 65)
        pygame.draw.rect(surface, COLORS["gold_light"], (int(wx - 10 * s), int(wy - 10 * s), int(20 * s), int(18 * s)), border_radius=max(1, int(3 * s)))
        pygame.draw.rect(surface, COLORS["wood_dark"], (int(wx - 10 * s), int(wy - 10 * s), int(20 * s), int(18 * s)), width=max(1, int(2 * s)), border_radius=max(1, int(3 * s)))
        pygame.draw.line(surface, COLORS["wood_dark"], (int(wx), int(wy - 10 * s)), (int(wx), int(wy + 8 * s)), max(1, int(1.5 * s)))
        pygame.draw.line(surface, COLORS["wood_dark"], (int(wx - 10 * s), int(wy - 1 * s)), (int(wx + 10 * s), int(wy - 1 * s)), max(1, int(1.5 * s)))
    chimney_x = mid + 42 * s
    chimney_y = top + 14 * s
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(chimney_x - 8 * s), int(chimney_y - 20 * s), int(16 * s), int(26 * s)))
    pygame.draw.rect(surface, COLORS["shadow_soft"], (int(chimney_x - 10 * s), int(chimney_y - 24 * s), int(20 * s), int(7 * s)), border_radius=max(1, int(2 * s)))
    for index in range(3):
        progress = (time * 0.45 + index * 0.33) % 1.0
        smoke_x = chimney_x + math.sin(time + index) * 5 * s
        smoke_y = chimney_y - 26 * s - progress * 38 * s
        alpha = int(100 * (1.0 - progress))
        smoke = pygame.Surface((int(18 * s), int(18 * s)), pygame.SRCALPHA)
        pygame.draw.circle(smoke, (240, 238, 225, max(10, alpha)), (int(9 * s), int(9 * s)), max(2, int((5 + progress * 7) * s)))
        surface.blit(smoke, (int(smoke_x - 9 * s), int(smoke_y - 9 * s)))
    sign_rect = pygame.Rect(int(mid - 30 * s), int(top + 42 * s), int(60 * s), int(18 * s))
    pygame.draw.rect(surface, COLORS["wood"], sign_rect, border_radius=max(1, int(4 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], sign_rect, width=max(1, int(2 * s)), border_radius=max(1, int(4 * s)))
    text(surface, "RUMAH", sign_rect.center, max(7, int(10 * s)), COLORS["cream"], bold=True, anchor="center")


def _draw_barn(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 4 * s, y + 2 * s, 170 * s, 44 * s, 60)
    left = x - 64 * s
    right = x + 64 * s
    top = y - 90 * s
    bottom = y + 4 * s
    mid = x
    pygame.draw.polygon(surface, scale_color(COLORS["roof_red"], 0.82), [(left, bottom), (mid, bottom + 24 * s), (right, bottom), (right, top + 42 * s), (mid, top + 18 * s), (left, top + 42 * s)])
    pygame.draw.polygon(surface, COLORS["roof_red"], [(mid, bottom + 24 * s), (right, bottom), (right, top + 42 * s), (mid, top + 18 * s)])
    pygame.draw.polygon(surface, COLORS["shadow"], [(left - 10 * s, top + 44 * s), (mid, top - 20 * s), (right + 10 * s, top + 44 * s), (mid, top + 68 * s)])
    pygame.draw.polygon(surface, COLORS["roof_green"], [(left - 10 * s, top + 44 * s), (mid, top - 20 * s), (mid, top + 68 * s)])
    pygame.draw.lines(surface, COLORS["shadow"], True, [(left - 10 * s, top + 44 * s), (mid, top - 20 * s), (right + 10 * s, top + 44 * s), (mid, top + 68 * s)], max(2, int(3 * s)))
    door = pygame.Rect(int(mid - 20 * s), int(bottom - 2 * s), int(40 * s), int(34 * s))
    pygame.draw.rect(surface, COLORS["cream_dark"], door, border_radius=max(1, int(4 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], door, width=max(2, int(3 * s)), border_radius=max(1, int(4 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (door.left, door.centery), (door.right, door.centery), max(1, int(2 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (door.centerx, door.top), (door.centerx, door.bottom), max(1, int(2 * s)))
    for index in range(3):
        pygame.draw.line(surface, COLORS["gold"], (int(left + 16 * s), int(top + 56 * s + index * 7 * s)), (int(left + 34 * s), int(top + 56 * s + index * 7 * s)), max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["gold_light"], (int(right - 34 * s), int(top + 46 * s), int(18 * s), int(16 * s)), border_radius=max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(right - 34 * s), int(top + 46 * s), int(18 * s), int(16 * s)), width=max(1, int(2 * s)), border_radius=max(1, int(2 * s)))


def _draw_market(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 2 * s, y + 2 * s, 150 * s, 38 * s, 55)
    left = x - 60 * s
    right = x + 60 * s
    top = y - 74 * s
    bottom = y + 2 * s
    pygame.draw.rect(surface, COLORS["wood"], (int(left), int(top + 30 * s), int(right - left), int(bottom - top - 20 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(left), int(top + 30 * s), int(right - left), int(bottom - top - 20 * s)), width=max(2, int(3 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.polygon(surface, COLORS["cream"], [(left - 10 * s, top + 30 * s), (x, top - 2 * s), (right + 10 * s, top + 30 * s), (right + 10 * s, top + 44 * s), (x, top + 12 * s), (left - 10 * s, top + 44 * s)])
    for index in range(6):
        stripe_left = left - 10 * s + index * (right - left + 20 * s) / 6
        stripe_right = stripe_left + (right - left + 20 * s) / 6
        color = COLORS["red"] if index % 2 == 0 else COLORS["cream"]
        pygame.draw.polygon(surface, color, [(stripe_left, top + 30 * s), (stripe_left + (right - left + 20 * s) / 12, top)
                                              , (stripe_right + (right - left + 20 * s) / 12, top), (stripe_right, top + 30 * s)])
    pygame.draw.line(surface, COLORS["wood_dark"], (left, bottom), (left, top + 30 * s), max(2, int(3 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (right, bottom), (right, top + 30 * s), max(2, int(3 * s)))
    for index, item in enumerate(("carrot", "corn", "bread")):
        cx = x - 28 * s + index * 28 * s
        pygame.draw.circle(surface, COLORS["white"], (int(cx), int(bottom - 12 * s)), max(3, int(10 * s)))
        draw_icon(surface, item, (int(cx), int(bottom - 12 * s)), int(14 * s), COLORS["orange"])
    sign = pygame.Rect(int(x - 38 * s), int(top + 48 * s), int(76 * s), int(18 * s))
    pygame.draw.rect(surface, COLORS["cream"], sign, border_radius=max(1, int(4 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], sign, width=max(1, int(2 * s)), border_radius=max(1, int(4 * s)))
    text(surface, "PASAR", sign.center, max(7, int(10 * s)), COLORS["wood_dark"], bold=True, anchor="center")


def _draw_windmill(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 2 * s, y + 2 * s, 110 * s, 32 * s, 55)
    base = pygame.Rect(int(x - 34 * s), int(y - 74 * s), int(68 * s), int(78 * s))
    pygame.draw.rect(surface, COLORS["cream_dark"], base, border_radius=max(2, int(10 * s)))
    pygame.draw.rect(surface, COLORS["shadow_soft"], base, width=max(2, int(3 * s)), border_radius=max(2, int(10 * s)))
    pygame.draw.polygon(surface, COLORS["roof_blue"], [(x - 42 * s, y - 70 * s), (x, y - 110 * s), (x + 42 * s, y - 70 * s)])
    pygame.draw.lines(surface, COLORS["shadow"], True, [(x - 42 * s, y - 70 * s), (x, y - 110 * s), (x + 42 * s, y - 70 * s)], max(2, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 10 * s), int(y - 22 * s), int(20 * s), int(26 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["gold_light"], (int(x - 8 * s), int(y - 60 * s), int(16 * s), int(14 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 8 * s), int(y - 60 * s), int(16 * s), int(14 * s)), width=max(1, int(2 * s)), border_radius=max(1, int(3 * s)))
    hub = (x, y - 64 * s)
    angle = time * 1.2
    for index in range(4):
        blade_angle = angle + index * math.pi / 2
        end_x = hub[0] + math.cos(blade_angle) * 58 * s
        end_y = hub[1] + math.sin(blade_angle) * 58 * s
        perp = (math.cos(blade_angle + math.pi / 2) * 5 * s, math.sin(blade_angle + math.pi / 2) * 5 * s)
        pygame.draw.polygon(surface, COLORS["cream"], [(int(hub[0]), int(hub[1])), (int(end_x + perp[0]), int(end_y + perp[1])), (int(end_x - perp[0]), int(end_y - perp[1]))])
        pygame.draw.lines(surface, COLORS["wood_dark"], True, [(int(hub[0]), int(hub[1])), (int(end_x + perp[0]), int(end_y + perp[1])), (int(end_x - perp[0]), int(end_y - perp[1]))], max(1, int(2 * s)))
    pygame.draw.circle(surface, COLORS["gold"], (int(hub[0]), int(hub[1])), max(2, int(7 * s)))


def _draw_coop(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 1 * s, y + 2 * s, 90 * s, 26 * s, 55)
    left = x - 44 * s
    right = x + 44 * s
    top = y - 54 * s
    bottom = y + 2 * s
    pygame.draw.rect(surface, COLORS["wood"], (int(left), int(top + 20 * s), int(right - left), int(bottom - top - 18 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(left), int(top + 20 * s), int(right - left), int(bottom - top - 18 * s)), width=max(2, int(3 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.polygon(surface, COLORS["roof_orange"], [(left - 8 * s, top + 24 * s), (x, top - 4 * s), (right + 8 * s, top + 24 * s)])
    pygame.draw.lines(surface, COLORS["wood_dark"], True, [(left - 8 * s, top + 24 * s), (x, top - 4 * s), (right + 8 * s, top + 24 * s)], max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["shadow"], (int(x - 11 * s), int(bottom - 24 * s), int(22 * s), int(26 * s)), border_radius=max(1, int(3 * s)))
    for index in range(3):
        pygame.draw.line(surface, COLORS["cream_dark"], (int(left + 12 * s), int(top + 34 * s + index * 6 * s)), (int(right - 12 * s), int(top + 34 * s + index * 6 * s)), max(1, int(1.5 * s)))


def _draw_well(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x, y + 2 * s, 100 * s, 30 * s, 55)
    pygame.draw.ellipse(surface, COLORS["shadow_soft"], (int(x - 42 * s), int(y - 20 * s), int(84 * s), int(34 * s)))
    pygame.draw.ellipse(surface, (142, 138, 127), (int(x - 38 * s), int(y - 24 * s), int(76 * s), int(30 * s)))
    pygame.draw.ellipse(surface, (86, 110, 130), (int(x - 30 * s), int(y - 20 * s), int(60 * s), int(22 * s)))
    pygame.draw.ellipse(surface, COLORS["water"], (int(x - 27 * s), int(y - 18 * s), int(54 * s), int(17 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (int(x - 34 * s), int(y - 24 * s)), (int(x - 34 * s), int(y - 72 * s)), max(2, int(4 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (int(x + 34 * s), int(y - 24 * s)), (int(x + 34 * s), int(y - 72 * s)), max(2, int(4 * s)))
    pygame.draw.polygon(surface, COLORS["roof_red"], [(x - 46 * s, y - 72 * s), (x, y - 96 * s), (x + 46 * s, y - 72 * s)])
    pygame.draw.lines(surface, COLORS["shadow"], True, [(x - 46 * s, y - 72 * s), (x, y - 96 * s), (x + 46 * s, y - 72 * s)], max(1, int(2 * s)))
    pygame.draw.line(surface, COLORS["wood"], (int(x - 30 * s), int(y - 68 * s)), (int(x + 30 * s), int(y - 68 * s)), max(2, int(3 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (int(x), int(y - 68 * s)), (int(x), int(y - 42 * s)), max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["wood"], (int(x - 5 * s), int(y - 46 * s), int(10 * s), int(9 * s)), border_radius=max(1, int(2 * s)))


def _draw_silo(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x, y + 2 * s, 82 * s, 24 * s, 55)
    body = pygame.Rect(int(x - 28 * s), int(y - 88 * s), int(56 * s), int(92 * s))
    pygame.draw.rect(surface, COLORS["cream_dark"], body, border_radius=max(3, int(8 * s)))
    pygame.draw.rect(surface, COLORS["shadow_soft"], body, width=max(2, int(3 * s)), border_radius=max(3, int(8 * s)))
    for index in range(4):
        pygame.draw.line(surface, COLORS["shadow_soft"], (int(x - 27 * s), int(y - 70 * s + index * 16 * s)), (int(x + 27 * s), int(y - 70 * s + index * 16 * s)), max(1, int(2 * s)))
    pygame.draw.ellipse(surface, COLORS["roof_blue"], (int(x - 30 * s), int(y - 104 * s), int(60 * s), int(28 * s)))
    pygame.draw.ellipse(surface, COLORS["shadow"], (int(x - 30 * s), int(y - 104 * s), int(60 * s), int(28 * s)), max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 8 * s), int(y - 28 * s), int(16 * s), int(28 * s)), border_radius=max(1, int(3 * s)))


def _draw_lighthouse(surface: pygame.Surface, x: float, y: float, scale: float, time: float) -> None:
    s = scale
    blob_shadow(surface, x + 2 * s, y + 2 * s, 86 * s, 26 * s, 60)
    pygame.draw.polygon(
        surface,
        COLORS["stone_dark"],
        [(x - 26 * s, y + 2 * s), (x + 26 * s, y + 2 * s), (x + 20 * s, y - 14 * s), (x - 20 * s, y - 14 * s)],
    )
    pygame.draw.polygon(
        surface,
        COLORS["stone"],
        [(x - 22 * s, y + 1 * s), (x + 22 * s, y + 1 * s), (x + 17 * s, y - 13 * s), (x - 17 * s, y - 13 * s)],
    )
    top_y = y - 92 * s
    lower_y = y - 14 * s
    pygame.draw.polygon(
        surface,
        COLORS["stone_dark"],
        [(x - 18 * s, lower_y), (x + 18 * s, lower_y), (x + 12 * s, top_y), (x - 12 * s, top_y)],
    )
    pygame.draw.polygon(
        surface,
        COLORS["stone_light"],
        [(x - 15 * s, lower_y), (x + 4 * s, lower_y), (x + 2 * s, top_y), (x - 10 * s, top_y)],
    )
    pygame.draw.polygon(
        surface,
        COLORS["cream_dark"],
        [(x + 4 * s, lower_y), (x + 15 * s, lower_y), (x + 10 * s, top_y), (x + 2 * s, top_y)],
    )
    for index in range(3):
        stripe_y = lower_y - (10 + index * 22) * s
        half = (15 - index * 1.6) * s
        pygame.draw.polygon(
            surface,
            COLORS["red"],
            [(x - half, stripe_y), (x + half, stripe_y), (x + half - 2 * s, stripe_y - 7 * s), (x - half + 2 * s, stripe_y - 7 * s)],
        )
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 6 * s), int(y - 2 * s), int(12 * s), int(16 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood"], (int(x - 4 * s), int(y), int(8 * s), int(12 * s)), border_radius=max(1, int(2 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 18 * s), int(top_y - 4 * s), int(36 * s), int(6 * s)), border_radius=max(1, int(2 * s)))
    for side in (-1, 1):
        pygame.draw.line(surface, COLORS["wood_dark"], (x + side * 15 * s, top_y - 2 * s), (x + side * 15 * s, top_y - 14 * s), max(1, int(2 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (x - 17 * s, top_y - 14 * s), (x + 17 * s, top_y - 14 * s), max(1, int(2 * s)))
    lamp_y = top_y - 24 * s
    glow(surface, x, lamp_y, int(26 * s), COLORS["gold_light"], 55)
    pygame.draw.rect(surface, COLORS["gold_light"], (int(x - 10 * s), int(lamp_y - 2 * s), int(20 * s), int(14 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.rect(surface, COLORS["wood_dark"], (int(x - 10 * s), int(lamp_y - 2 * s), int(20 * s), int(14 * s)), width=max(1, int(2 * s)), border_radius=max(1, int(3 * s)))
    pygame.draw.line(surface, COLORS["wood_dark"], (x, lamp_y - 2 * s), (x, lamp_y + 12 * s), max(1, int(1.5 * s)))
    pygame.draw.polygon(surface, COLORS["red"], [(x - 13 * s, lamp_y - 2 * s), (x, lamp_y - 16 * s), (x + 13 * s, lamp_y - 2 * s)])
    pygame.draw.line(surface, COLORS["shadow"], (x - 13 * s, lamp_y - 2 * s), (x, lamp_y - 16 * s), max(1, int(2 * s)))
    pygame.draw.line(surface, COLORS["shadow"], (x + 13 * s, lamp_y - 2 * s), (x, lamp_y - 16 * s), max(1, int(2 * s)))
    pygame.draw.circle(surface, COLORS["gold"], (int(x), int(lamp_y + 5 * s)), max(1, int(3 * s)))
    draw_lighthouse_beam(surface, x, lamp_y + 5 * s, s, time, 0.55)


def draw_npc(surface: pygame.Surface, x: float, y: float, scale: float, time: float, variant: int) -> None:
    draw_character(surface, x, y, scale, False, time + variant, "down", variant + 1)


def draw_sparkle(surface: pygame.Surface, x: float, y: float, radius: float, color: Tuple[int, int, int], alpha: int) -> None:
    if alpha <= 0:
        return
    temp = pygame.Surface((int(radius * 2 + 2), int(radius * 2 + 2)), pygame.SRCALPHA)
    center = int(radius + 1)
    pygame.draw.line(temp, (color[0], color[1], color[2], alpha), (center - int(radius), center), (center + int(radius), center), 2)
    pygame.draw.line(temp, (color[0], color[1], color[2], alpha), (center, center - int(radius)), (center, center + int(radius)), 2)
    surface.blit(temp, (int(x - radius - 1), int(y - radius - 1)))


def draw_cloud_shadow(surface: pygame.Surface, x: float, y: float, width: float, height: float) -> None:
    temp = pygame.Surface((int(width), int(height)), pygame.SRCALPHA)
    pygame.draw.ellipse(temp, (25, 45, 30, 26), temp.get_rect())
    pygame.draw.ellipse(temp, (25, 45, 30, 18), (int(width * 0.2), int(-height * 0.15), int(width * 0.5), int(height * 1.2)))
    surface.blit(temp, (int(x - width / 2), int(y - height / 2)))
