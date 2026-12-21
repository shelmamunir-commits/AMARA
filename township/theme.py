import math
from typing import Dict, List, Optional, Tuple

import pygame

WIDTH = 1280
HEIGHT = 720
FPS = 60

COLORS = {
    "ink": (52, 38, 28),
    "ink_soft": (92, 70, 54),
    "cream": (255, 248, 232),
    "paper": (255, 252, 244),
    "paper_dark": (244, 231, 207),
    "gold": (246, 186, 58),
    "gold_dark": (203, 137, 28),
    "gold_light": (255, 224, 138),
    "green": (84, 169, 78),
    "green_dark": (47, 112, 55),
    "green_light": (144, 207, 107),
    "teal": (56, 156, 154),
    "teal_dark": (30, 105, 108),
    "blue": (81, 157, 212),
    "blue_dark": (38, 91, 145),
    "sky": (169, 220, 240),
    "water": (79, 177, 208),
    "water_dark": (43, 130, 161),
    "sand": (236, 210, 150),
    "grass": (112, 181, 83),
    "grass_dark": (82, 146, 66),
    "grass_light": (143, 203, 103),
    "path": (213, 177, 124),
    "path_dark": (180, 141, 93),
    "soil": (159, 108, 68),
    "soil_dark": (119, 75, 49),
    "red": (207, 79, 68),
    "red_dark": (151, 48, 44),
    "orange": (231, 139, 57),
    "pink": (238, 145, 158),
    "white": (255, 255, 255),
    "black": (26, 20, 16),
    "shadow": (51, 41, 31),
    "shadow_soft": (96, 79, 61),
    "night": (27, 40, 75),
    "purple": (133, 105, 196),
    "wood": (178, 122, 76),
    "wood_dark": (124, 78, 47),
    "wood_light": (208, 158, 108),
    "stone": (154, 143, 126),
    "stone_dark": (105, 96, 85),
    "stone_light": (196, 184, 162),
    "moss": (104, 138, 84),
    "roof_red": (199, 83, 67),
    "roof_blue": (76, 119, 168),
    "roof_green": (74, 137, 101),
    "roof_orange": (214, 128, 58),
    "window": (255, 232, 150),
    "skin": (242, 197, 155),
    "skin_dark": (210, 157, 115),
    "hair": (92, 56, 36),
    "hair_light": (128, 83, 50),
    "denim": (77, 114, 150),
    "cream_dark": (235, 218, 189),
}

FONT_NAMES = [
    "Avenir Next",
    "Arial Rounded MT Bold",
    "Poppins",
    "Helvetica",
    "Arial",
]

_FONT_CACHE: Dict[Tuple[int, bool, bool], pygame.font.Font] = {}


def get_font(size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
    key = (size, bold, italic)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    font = None
    try:
        font = pygame.font.SysFont(",".join(FONT_NAMES), size, bold=bold, italic=italic)
    except Exception:
        font = None
    if font is None:
        font = pygame.font.Font(None, size)
    _FONT_CACHE[key] = font
    return font


def text(
    surface: pygame.Surface,
    value: str,
    pos: Tuple[int, int],
    size: int = 18,
    color: Tuple[int, int, int] = COLORS["ink"],
    bold: bool = False,
    italic: bool = False,
    anchor: str = "topleft",
    shadow: bool = False,
) -> pygame.Rect:
    font = get_font(size, bold, italic)
    image = font.render(value, True, color)
    rect = image.get_rect()
    setattr(rect, anchor, pos)
    if shadow:
        shadow_image = font.render(value, True, COLORS["shadow"])
        shadow_rect = shadow_image.get_rect()
        setattr(shadow_rect, anchor, (pos[0] + 2, pos[1] + 3))
        surface.blit(shadow_image, shadow_rect)
    surface.blit(image, rect)
    return rect


def text_width(value: str, size: int, bold: bool = False, italic: bool = False) -> int:
    return get_font(size, bold, italic).size(value)[0]


def fit_size(value: str, size: int, max_width: int, bold: bool = False) -> int:
    while size > 11 and text_width(value, size, bold) > max_width:
        size -= 1
    return size


def ellipsize(value: str, size: int, max_width: int, bold: bool = False) -> str:
    if text_width(value, size, bold) <= max_width:
        return value
    while value and text_width(value + "…", size, bold) > max_width:
        value = value[:-1]
    return value.rstrip() + "…"


def wrap_text(value: str, size: int, max_width: int, bold: bool = False) -> List[str]:
    font = get_font(size, bold)
    words = value.split()
    lines: List[str] = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_text_block(
    surface: pygame.Surface,
    value: str,
    pos: Tuple[int, int],
    size: int,
    color: Tuple[int, int, int],
    max_width: int,
    line_gap: int = 4,
    bold: bool = False,
) -> int:
    x, y = pos
    lines = wrap_text(value, size, max_width, bold)
    for line in lines:
        text(surface, line, (x, y), size, color, bold=bold)
        y += get_font(size, bold).get_linesize() + line_gap
    return y


def panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: Tuple[int, int, int] = COLORS["paper"],
    radius: int = 18,
    shadow: bool = True,
    border: int = 0,
    border_color: Optional[Tuple[int, int, int]] = None,
) -> None:
    if shadow:
        shadow_rect = rect.move(0, 6)
        shadow_surface = pygame.Surface((shadow_rect.w, shadow_rect.h), pygame.SRCALPHA)
        pygame.draw.rect(
            shadow_surface,
            (50, 38, 28, 78),
            shadow_surface.get_rect(),
            border_radius=radius,
        )
        surface.blit(shadow_surface, shadow_rect.topleft)
        # Bawah panel terasa seperti pondasi batu yang menopang kayu.
        pygame.draw.rect(surface, COLORS["stone_dark"], rect.move(0, 3), border_radius=radius)
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if sum(color) > 560 and rect.h >= 24:
        inset = rect.inflate(-8, -8)
        if inset.w > 0 and inset.h > 0:
            highlight = pygame.Surface((inset.w, 2), pygame.SRCALPHA)
            highlight.fill((255, 248, 220, 95))
            surface.blit(highlight, (inset.x, inset.y + 1))
    if border > 0:
        pygame.draw.rect(
            surface,
            border_color or COLORS["paper_dark"],
            rect,
            width=border,
            border_radius=radius,
        )


def button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    hovered: bool = False,
    pressed: bool = False,
    color: Tuple[int, int, int] = COLORS["green"],
    text_color: Tuple[int, int, int] = COLORS["white"],
    size: int = 18,
    bold: bool = True,
    icon: Optional[str] = None,
    disabled: bool = False,
    radius: int = 14,
) -> None:
    base = color
    if disabled:
        base = COLORS["cream_dark"]
        text_color = COLORS["shadow_soft"]
    elif pressed:
        base = tuple(max(0, channel - 28) for channel in color)
    elif hovered:
        base = tuple(min(255, channel + 22) for channel in color)
    # Tombol berwarna terang memakai teks gelap agar tetap terbaca.
    if not disabled and sum(color) > 550:
        text_color = COLORS["ink"]
    offset = 3 if pressed and not disabled else 0
    draw_rect = rect.move(0, offset)
    radius = max(6, min(radius, draw_rect.h // 3, draw_rect.w // 3))
    # Alas batu + bingkai kayu memberi kesan tombol yang bisa ditekan.
    foundation = draw_rect.move(0, 2 if pressed else 4)
    pygame.draw.rect(surface, COLORS["stone_dark"], foundation, border_radius=radius)
    panel(surface, draw_rect, base, radius=radius, shadow=False)
    pygame.draw.rect(surface, COLORS["wood_dark"], draw_rect, width=3, border_radius=radius)
    if not disabled:
        cap = pygame.Rect(draw_rect.x + 6, draw_rect.y + 4, max(0, draw_rect.w - 12), max(2, draw_rect.h // 4))
        shine = pygame.Surface((cap.w, cap.h), pygame.SRCALPHA)
        shine.fill((255, 246, 214, 52 if hovered else 32))
        surface.blit(shine, (cap.x, cap.y))
    label_rect = draw_rect.copy()
    if icon:
        if not label:
            icon_size = min(24, draw_rect.h - 12, draw_rect.w - 10)
            draw_icon(surface, icon, (draw_rect.centerx, draw_rect.centery), icon_size, text_color)
        elif draw_rect.w < 130:
            icon_size = min(22, draw_rect.h - 12, draw_rect.w - 10)
            draw_icon(surface, icon, (draw_rect.x + 20, draw_rect.centery), icon_size, text_color)
            label_rect.x += 36
            label_rect.w -= 36
        else:
            icon_size = min(30, draw_rect.h - 12, draw_rect.w - 10)
            draw_icon(surface, icon, (draw_rect.x + 26, draw_rect.centery), icon_size, text_color)
            label_rect.x += 46
            label_rect.w -= 46
    size = fit_size(label, size, max(10, label_rect.w - 10), bold)
    # Bayangan hanya untuk teks terang; pada teks gelap membuat huruf tampak dobel.
    if label:
        text(surface, label, label_rect.center, size, text_color, bold=bold, anchor="center", shadow=False)


def draw_icon(
    surface: pygame.Surface,
    name: str,
    center: Tuple[int, int],
    size: int,
    color: Tuple[int, int, int] = COLORS["white"],
) -> None:
    x, y = center
    s = max(8, int(size))
    half = s // 2
    if name == "coin":
        pygame.draw.circle(surface, COLORS["gold_dark"], (x, y + 1), half)
        pygame.draw.circle(surface, COLORS["gold"], (x, y), half)
        pygame.draw.circle(surface, COLORS["gold_light"], (x - half // 4, y - half // 4), max(1, half // 3))
        text(surface, "C", (x, y), max(8, int(s * 0.6)), COLORS["gold_dark"], bold=True, anchor="center")
    elif name == "gem":
        points = [(x, y - half), (x + half, y - half // 4), (x + half // 2, y + half), (x - half // 2, y + half), (x - half, y - half // 4)]
        pygame.draw.polygon(surface, COLORS["teal_dark"], points)
        pygame.draw.polygon(surface, COLORS["teal"], [(px, py - 2) for px, py in points])
        pygame.draw.line(surface, COLORS["white"], (x - half // 2, y - half // 3), (x, y - half + 2), 2)
    elif name == "xp":
        points = []
        for index in range(10):
            angle = -math.pi / 2 + index * math.pi / 5
            radius = half if index % 2 == 0 else half * 0.46
            points.append((x + math.cos(angle) * radius, y + math.sin(angle) * radius))
        pygame.draw.polygon(surface, COLORS["gold_dark"], points)
        pygame.draw.polygon(surface, COLORS["gold_light"], [(px, py - 1) for px, py in points])
    elif name == "hammer":
        pygame.draw.line(surface, COLORS["wood_dark"], (x - half // 2, y + half), (x + half // 3, y - half // 3), max(3, s // 7))
        head = pygame.Rect(0, 0, int(s * 0.66), int(s * 0.34))
        head.center = (x + half // 3, y - half // 2)
        pygame.draw.rect(surface, color, head, border_radius=4)
        pygame.draw.rect(surface, COLORS["shadow"], head, width=2, border_radius=4)
    elif name == "clipboard":
        board = pygame.Rect(0, 0, int(s * 0.7), int(s * 0.84))
        board.center = (x, y + 2)
        pygame.draw.rect(surface, COLORS["paper"], board, border_radius=5)
        pygame.draw.rect(surface, color, board, width=3, border_radius=5)
        pygame.draw.rect(surface, color, pygame.Rect(x - s // 6, y - half, s // 3, max(3, s // 8)), border_radius=3)
        for offset in (-5, 2, 9):
            pygame.draw.line(surface, COLORS["ink_soft"], (x - s // 5, y + offset), (x + s // 5, y + offset), 2)
    elif name == "crate":
        box = pygame.Rect(0, 0, int(s * 0.72), int(s * 0.66))
        box.center = (x, y + 2)
        pygame.draw.rect(surface, COLORS["wood"], box, border_radius=4)
        pygame.draw.rect(surface, COLORS["wood_dark"], box, width=3, border_radius=4)
        pygame.draw.line(surface, COLORS["wood_dark"], (box.left + 3, box.centery), (box.right - 3, box.centery), 2)
        pygame.draw.line(surface, COLORS["wood_dark"], (box.centerx, box.top + 3), (box.centerx, box.bottom - 3), 2)
    elif name == "shop":
        pygame.draw.rect(surface, COLORS["cream"], (x - half, y - half // 3, s, int(s * 0.64)), border_radius=4)
        pygame.draw.rect(surface, color, (x - half, y - half // 3, s, int(s * 0.64)), width=2, border_radius=4)
        for stripe in range(4):
            left = x - half + stripe * (s // 4)
            pygame.draw.polygon(surface, COLORS["red"] if stripe % 2 == 0 else COLORS["cream"], [(left, y - half // 3), (left + s // 8, y - half // 3), (left + s // 8, y + half // 3), (left, y + half // 3)])
        pygame.draw.line(surface, COLORS["brown"] if "brown" in COLORS else COLORS["wood_dark"], (x - half, y + 2), (x + half, y + 2), 2)
    elif name == "gear":
        for index in range(8):
            angle = index * math.pi / 4
            px = x + math.cos(angle) * half
            py = y + math.sin(angle) * half
            pygame.draw.circle(surface, color, (int(px), int(py)), max(2, s // 8))
        pygame.draw.circle(surface, color, (x, y), max(4, half - 2))
        pygame.draw.circle(surface, COLORS["paper"], (x, y), max(2, half // 3))
    elif name == "close":
        pygame.draw.line(surface, color, (x - half, y - half), (x + half, y + half), max(2, s // 7))
        pygame.draw.line(surface, color, (x + half, y - half), (x - half, y + half), max(2, s // 7))
    elif name == "seed":
        pygame.draw.circle(surface, COLORS["soil"], (x - 2, y + 3), half // 2)
        pygame.draw.ellipse(surface, COLORS["green"], (x - half, y - half, half, int(s * 0.7)))
        pygame.draw.line(surface, COLORS["green_dark"], (x, y), (x, y + half // 2), 2)
    elif name == "milk":
        pygame.draw.rect(surface, COLORS["white"], (x - half // 3, y - half // 2, int(s * 0.66), int(s * 0.9)), border_radius=4)
        pygame.draw.rect(surface, color, (x - half // 3, y - half // 2, int(s * 0.66), int(s * 0.9)), width=2, border_radius=4)
        pygame.draw.rect(surface, COLORS["blue"], (x - half // 4, y + 2, int(s * 0.5), half // 2), border_radius=2)
    elif name == "egg":
        pygame.draw.ellipse(surface, COLORS["cream"], (x - half // 2, y - half, int(s * 0.9), int(s * 1.0)))
        pygame.draw.ellipse(surface, COLORS["paper_dark"], (x - half // 2, y - half, int(s * 0.9), int(s * 1.0)), 2)
    elif name == "wheat":
        pygame.draw.line(surface, COLORS["green_dark"], (x, y + half), (x, y - half), max(2, s // 8))
        for offset in (-half // 3, 0, half // 3):
            pygame.draw.ellipse(surface, COLORS["gold"], (x + offset - 3, y - half + 2, 6, half))
    elif name == "carrot":
        pygame.draw.polygon(surface, COLORS["orange"], [(x - half // 3, y - half // 3), (x + half // 3, y - half // 3), (x, y + half)])
        pygame.draw.line(surface, COLORS["green"], (x, y - half // 3), (x - half // 3, y - half), 2)
        pygame.draw.line(surface, COLORS["green"], (x, y - half // 3), (x + half // 3, y - half), 2)
    elif name == "corn":
        pygame.draw.ellipse(surface, COLORS["gold"], (x - half // 2, y - half // 2, half, int(s * 0.9)))
        for offset in (-4, 0, 4):
            pygame.draw.line(surface, COLORS["gold_dark"], (x + offset, y - half // 2 + 4), (x + offset, y + half // 2), 2)
        pygame.draw.line(surface, COLORS["green"], (x - half // 2, y + half // 2), (x - half, y + half), 3)
    elif name == "bread":
        pygame.draw.ellipse(surface, COLORS["orange"], (x - half, y - half // 2, s, int(s * 0.8)))
        pygame.draw.line(surface, COLORS["gold_dark"], (x - half // 2, y - half // 4), (x + half // 2, y - half // 4), 2)
        pygame.draw.line(surface, COLORS["gold_dark"], (x - half // 3, y + 2), (x + half // 3, y + 2), 2)
    elif name == "cheese":
        pygame.draw.polygon(surface, COLORS["gold"], [(x - half, y + half // 2), (x + half, y + half // 2), (x + half, y - half // 2), (x - half // 2, y - half // 2), (x - half, y)])
        pygame.draw.circle(surface, COLORS["gold_dark"], (x, y + 2), 3)
        pygame.draw.circle(surface, COLORS["gold_dark"], (x + half // 2, y + 4), 2)
    elif name == "clock":
        pygame.draw.circle(surface, color, (x, y), half, 2)
        pygame.draw.line(surface, color, (x, y), (x, y - half // 2), 2)
        pygame.draw.line(surface, color, (x, y), (x + half // 2, y), 2)
    elif name == "lighthouse":
        pygame.draw.polygon(
            surface,
            COLORS["cream"],
            [(x - half // 2, y + half), (x + half // 2, y + half), (x + half // 4, y - half // 4), (x - half // 4, y - half // 4)],
        )
        pygame.draw.polygon(
            surface,
            COLORS["red"],
            [(x - half // 2 + 2, y + half // 3), (x + half // 2 - 2, y + half // 3), (x + half // 3, y), (x - half // 3, y)],
        )
        pygame.draw.rect(surface, color, (x - half // 3, y - half // 2, max(4, half * 2 // 3), max(4, half // 2)), border_radius=3)
        pygame.draw.polygon(surface, COLORS["gold_light"], [(x, y), (x + half, y - half // 2), (x + half, y + half // 4)])
        pygame.draw.polygon(surface, COLORS["gold_light"], [(x, y), (x - half, y - half // 2), (x - half, y + half // 4)])
    elif name == "storm":
        pygame.draw.ellipse(surface, COLORS["stone_light"], (x - half, y - half // 2, s, half))
        pygame.draw.ellipse(surface, COLORS["stone"], (x - half // 2, y - half, s - half // 2, half))
        pygame.draw.polygon(surface, COLORS["gold_light"], [(x - half // 6, y), (x + half // 3, y), (x, y + half // 2), (x + half // 3, y + half // 2), (x - half // 3, y + half)])
    elif name == "wind":
        for index, offset in enumerate((-half // 2, 0, half // 2)):
            end_x = x + half - index * (half // 3)
            pygame.draw.line(surface, color, (x - half, y + offset), (end_x, y + offset), max(2, s // 10))
            pygame.draw.arc(surface, color, (end_x - half // 2, y + offset - half // 3, half, half // 2), 0, math.pi, max(2, s // 10))
    elif name == "granary":
        pygame.draw.rect(surface, COLORS["wood"], (x - half // 2, y - half // 4, half, half + half // 4), border_radius=4)
        pygame.draw.polygon(surface, COLORS["wood_dark"], [(x - half, y - half // 4), (x, y - half), (x + half, y - half // 4)])
        pygame.draw.line(surface, color, (x - half // 2, y + half // 8), (x + half // 2, y + half // 8), 2)
        pygame.draw.rect(surface, COLORS["gold_light"], (x - half // 6, y + half // 4, max(3, half // 3), max(3, half // 3)), border_radius=2)
    elif name == "fence":
        for offset in (-half // 2, 0, half // 2):
            pygame.draw.rect(surface, color, (x + offset - max(2, s // 12), y - half // 2, max(4, s // 6), s), border_radius=2)
        pygame.draw.rect(surface, COLORS["wood_light"], (x - half, y - half // 4, s, max(3, s // 8)))
        pygame.draw.rect(surface, COLORS["wood_light"], (x - half, y + half // 5, s, max(3, s // 8)))
    elif name == "help":
        pygame.draw.circle(surface, color, (x, y), half, max(2, s // 10))
        text(surface, "?", (x, y), max(8, int(s * 0.75)), color, bold=True, anchor="center")
    elif name == "check":
        pygame.draw.lines(surface, color, False, [(x - half, y), (x - half // 3, y + half // 2), (x + half, y - half // 2)], max(3, s // 6))
    elif name == "lock":
        pygame.draw.rect(surface, color, (x - half, y, s, half), border_radius=3)
        pygame.draw.arc(surface, color, (x - half // 2, y - half, half, half * 2), 0, math.pi, max(2, s // 7))
        pygame.draw.circle(surface, COLORS["paper"], (x, y + half // 2), 2)
    elif name == "sun":
        pygame.draw.circle(surface, COLORS["gold"], (x, y), half // 2)
        for index in range(8):
            angle = index * math.pi / 4
            start = (x + math.cos(angle) * (half // 2 + 3), y + math.sin(angle) * (half // 2 + 3))
            end = (x + math.cos(angle) * (half // 2 + 8), y + math.sin(angle) * (half // 2 + 8))
            pygame.draw.line(surface, COLORS["gold"], start, end, 2)
    elif name == "moon":
        pygame.draw.circle(surface, COLORS["gold_light"], (x, y), half)
        pygame.draw.circle(surface, COLORS["night"], (x + half // 3, y - half // 4), half)
    elif name == "water":
        pygame.draw.polygon(surface, COLORS["water"], [(x, y - half), (x + half, y), (x, y + half), (x - half, y)])
        pygame.draw.line(surface, COLORS["white"], (x - half // 3, y), (x + half // 3, y), 2)
    elif name == "arrow":
        pygame.draw.polygon(surface, color, [(x - half, y), (x, y - half), (x + half, y), (x, y + half)])
    elif name == "heart":
        pygame.draw.circle(surface, COLORS["red"], (x - half // 2, y - half // 3), half // 2)
        pygame.draw.circle(surface, COLORS["red"], (x + half // 2, y - half // 3), half // 2)
        pygame.draw.polygon(surface, COLORS["red"], [(x - half, y - half // 4), (x + half, y - half // 4), (x, y + half)])
    else:
        pygame.draw.circle(surface, color, (x, y), half)


def draw_progress(
    surface: pygame.Surface,
    rect: pygame.Rect,
    ratio: float,
    fill: Tuple[int, int, int] = COLORS["green"],
    bg: Tuple[int, int, int] = COLORS["cream_dark"],
) -> None:
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(surface, bg, rect, border_radius=rect.h // 2)
    if ratio > 0:
        fill_rect = pygame.Rect(rect.x, rect.y, max(rect.h, int(rect.w * ratio)), rect.h)
        pygame.draw.rect(surface, fill, fill_rect, border_radius=rect.h // 2)
        highlight = pygame.Rect(rect.x + 2, rect.y + 2, max(0, fill_rect.w - 4), max(1, rect.h // 3))
        pygame.draw.rect(surface, COLORS["gold_light"], highlight, border_radius=highlight.h // 2)
    pygame.draw.rect(surface, COLORS["shadow"], rect, width=1, border_radius=rect.h // 2)
