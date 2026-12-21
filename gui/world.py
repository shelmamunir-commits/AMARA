import math
import random
import tkinter as tk

from content.game_content import NPCS
from gui.theme import COLORS, font

VIEW_W = 1100
VIEW_H = 560

VILLAGE = {
    "name": "Desa Lembah Amara",
    "width": 1800,
    "height": 1200,
    "spawn": (900.0, 720.0),
    "colliders": [
        (110, 160, 390, 360),
        (740, 130, 1060, 350),
        (1320, 210, 1560, 380),
        (560, 760, 860, 940),
        (40, 60, 70, 1140),
        (1730, 60, 1760, 1140),
        (40, 60, 1760, 90),
        (40, 1110, 1760, 1140),
    ],
    "interactables": [
        {"id": "home_door", "kind": "door_home", "x": 250.0, "y": 392.0, "radius": 95, "label": "Masuk Rumah"},
    ],
    "buildings": [
        {"id": "home", "x": 250.0, "y": 260.0, "w": 280, "h": 200, "roof": COLORS["roof_red"], "wall": COLORS["cream"], "label": "Rumah"},
        {"id": "townhall", "x": 900.0, "y": 240.0, "w": 320, "h": 220, "roof": COLORS["roof_blue"], "wall": "#F5E6CC", "label": "Balai Desa"},
        {"id": "shop", "x": 1440.0, "y": 295.0, "w": 240, "h": 170, "roof": COLORS["roof_orange"], "wall": "#FBE9CF", "label": "Toko Bu Warung"},
        {"id": "barn", "x": 710.0, "y": 850.0, "w": 300, "h": 180, "roof": "#8B5A3C", "wall": "#C98B5A", "label": "Kandang"},
    ],
    "trees": [
        (80, 130), (170, 110), (330, 110), (470, 120), (560, 180), (650, 120),
        (1120, 130), (1210, 150), (1320, 120), (1600, 130), (1700, 200),
        (90, 500), (120, 620), (90, 760), (120, 980), (90, 1080),
        (420, 700), (500, 620), (620, 700), (1180, 620), (1260, 700),
        (1680, 600), (1690, 760), (1700, 1000), (1620, 1080),
        (520, 1080), (620, 1100), (720, 1040), (940, 1080), (1040, 1040),
    ],
    "paths": [
        (170, 560, 860, 620),
        (470, 420, 540, 600),
        (880, 360, 950, 1120),
        (900, 560, 1460, 620),
        (1410, 420, 1470, 610),
        (180, 420, 260, 560),
        (430, 620, 620, 680),
        (660, 620, 900, 680),
        (920, 620, 1180, 680),
        (1180, 620, 1420, 680),
    ],
    "cows": [
        {"x": 980.0, "y": 900.0, "dx": 0.45, "ready": True, "timer": 0, "phase": 0.0},
        {"x": 1080.0, "y": 940.0, "dx": -0.38, "ready": True, "timer": 0, "phase": 1.7},
    ],
    "plots": [
        {"x": 220.0, "y": 900.0, "ripe": True, "timer": 0},
        {"x": 300.0, "y": 900.0, "ripe": True, "timer": 0},
        {"x": 380.0, "y": 900.0, "ripe": True, "timer": 0},
        {"x": 220.0, "y": 980.0, "ripe": False, "timer": 320},
        {"x": 300.0, "y": 980.0, "ripe": False, "timer": 420},
        {"x": 380.0, "y": 980.0, "ripe": True, "timer": 0},
    ],
}

HOME = {
    "name": "Rumah",
    "width": 1100,
    "height": 700,
    "spawn": (550.0, 620.0),
    "colliders": [
        (0, 0, 1100, 40),
        (0, 0, 40, 700),
        (1060, 0, 1100, 700),
        (0, 660, 500, 700),
        (600, 660, 1100, 700),
        (100, 120, 280, 340),
        (760, 180, 950, 300),
        (760, 420, 950, 480),
        (440, 380, 620, 480),
    ],
    "interactables": [
        {"id": "village_door", "kind": "door_village", "x": 550.0, "y": 655.0, "radius": 95, "label": "Kembali ke Desa"},
        {"id": "journal_desk", "kind": "desk", "x": 855.0, "y": 335.0, "radius": 95, "label": "Buka Buku Harian"},
        {"id": "bed", "kind": "bed", "x": 190.0, "y": 380.0, "radius": 95, "label": "Tidur & Simpan"},
    ],
    "buildings": [],
    "trees": [],
    "paths": [],
    "cows": [],
    "plots": [],
}


class World:
    def __init__(self, map_name: str):
        self.map_name = map_name
        data = VILLAGE if map_name == "village" else HOME
        self.name = data["name"]
        self.width = data["width"]
        self.height = data["height"]
        self.spawn = data["spawn"]
        self.colliders = list(data["colliders"])
        self.static_interactables = [dict(item) for item in data["interactables"]]
        self.buildings = list(data.get("buildings", []))
        self.trees = list(data.get("trees", []))
        self.paths = list(data.get("paths", []))
        self.cows = [dict(cow) for cow in data.get("cows", [])]
        self.plots = [dict(plot) for plot in data.get("plots", [])]
        self.npcs = []
        if map_name == "village":
            self.npcs = [dict(npc, phase=index * 1.4) for index, npc in enumerate(NPCS)]
            for tree_x, tree_y in self.trees:
                self.colliders.append((tree_x - 14, tree_y - 4, tree_x + 14, tree_y + 12))
        self.floating = []
        self._grass = []
        if map_name == "village":
            rng = random.Random(42)
            for _ in range(320):
                gx = rng.uniform(80, self.width - 80)
                gy = rng.uniform(100, self.height - 80)
                self._grass.append((gx, gy, rng.choice(["#5FAE45", "#6FBF52", "#4C9A39"])))

    def can_move(self, x: float, y: float) -> bool:
        left = x - 12
        right = x + 12
        top = y - 8
        bottom = y + 10
        if left < 45 or right > self.width - 45 or top < 55 or bottom > self.height - 45:
            return False
        if self._inside_pond(x, y):
            return False
        for x1, y1, x2, y2 in self.colliders:
            if left < x2 and right > x1 and top < y2 and bottom > y1:
                return False
        return True

    def _inside_pond(self, x: float, y: float) -> bool:
        if self.map_name != "village":
            return False
        dx = (x - 1450.0) / 228.0
        dy = (y - 900.0) / 148.0
        return dx * dx + dy * dy < 1.0

    def camera(self, player_x: float, player_y: float) -> tuple:
        cam_x = max(0.0, min(player_x - VIEW_W / 2, self.width - VIEW_W))
        cam_y = max(0.0, min(player_y - VIEW_H / 2, self.height - VIEW_H))
        if self.width < VIEW_W:
            cam_x = (self.width - VIEW_W) / 2
        if self.height < VIEW_H:
            cam_y = (self.height - VIEW_H) / 2
        return cam_x, cam_y

    def update(self, frame_count: int) -> None:
        for cow in self.cows:
            cow["x"] += cow["dx"]
            if cow["x"] < 920 or cow["x"] > 1180:
                cow["dx"] *= -1
            if not cow["ready"]:
                cow["timer"] -= 1
                if cow["timer"] <= 0:
                    cow["ready"] = True
        for plot in self.plots:
            if not plot["ripe"]:
                plot["timer"] -= 1
                if plot["timer"] <= 0:
                    plot["ripe"] = True
        for float_text in self.floating:
            float_text["y"] -= 0.8
            float_text["life"] -= 1
        self.floating = [item for item in self.floating if item["life"] > 0]

    def spawn_float(self, x: float, y: float, text: str, color: str = "#FFFFFF") -> None:
        self.floating.append({"x": x, "y": y, "text": text, "color": color, "life": 60})

    def interactables(self) -> list:
        items = [dict(item) for item in self.static_interactables]
        for npc in self.npcs:
            items.append(
                {
                    "id": npc["id"],
                    "kind": "npc",
                    "x": npc["x"],
                    "y": npc["y"],
                    "radius": 95,
                    "label": f"Bicara dengan {npc['name']}",
                }
            )
        for index, cow in enumerate(self.cows):
            label = "Perah Susu" if cow["ready"] else "Sapi sedang beristirahat"
            items.append(
                {
                    "id": f"cow_{index}",
                    "kind": "cow",
                    "x": cow["x"],
                    "y": cow["y"],
                    "radius": 85,
                    "label": label,
                    "_ref": cow,
                }
            )
        for index, plot in enumerate(self.plots):
            label = "Panen Gandum" if plot["ripe"] else "Tunggu Gandum Tumbuh"
            items.append(
                {
                    "id": f"plot_{index}",
                    "kind": "wheat",
                    "x": plot["x"],
                    "y": plot["y"],
                    "radius": 80,
                    "label": label,
                    "_ref": plot,
                }
            )
        return items

    def harvest_wheat(self, plot: dict) -> bool:
        if not plot["ripe"]:
            return False
        plot["ripe"] = False
        plot["timer"] = 600
        return True

    def milk_cow(self, cow: dict) -> bool:
        if not cow["ready"]:
            return False
        cow["ready"] = False
        cow["timer"] = 600
        return True

    def draw(self, canvas: tk.Canvas, cam_x: float, cam_y: float, player: dict, game, frame_count: int, nearby: dict = None) -> None:
        if self.map_name == "village":
            self._draw_village(canvas, cam_x, cam_y, player, game, frame_count, nearby)
        else:
            self._draw_home(canvas, cam_x, cam_y, player, game, frame_count, nearby)
        for item in self.floating:
            canvas.create_text(
                item["x"] - cam_x,
                item["y"] - cam_y,
                text=item["text"],
                font=font(11, True),
                fill=item["color"],
            )

    def _draw_village(self, canvas, cam_x, cam_y, player, game, frame_count, nearby):
        canvas.create_rectangle(0, 0, VIEW_W, VIEW_H, fill="#6FBF52", outline="")
        for gx, gy, color in self._grass:
            sx = gx - cam_x
            sy = gy - cam_y
            if -10 < sx < VIEW_W + 10 and -10 < sy < VIEW_H + 10:
                canvas.create_line(sx, sy, sx + 3, sy - 7, fill=color, width=1)
                canvas.create_line(sx + 4, sy, sx + 7, sy - 5, fill=color, width=1)
        self._draw_water(canvas, cam_x, cam_y, frame_count)
        for path in self.paths:
            x1, y1, x2, y2 = path
            canvas.create_rectangle(x1 - cam_x, y1 - cam_y, x2 - cam_x, y2 - cam_y, fill="#D9BE8C", outline="#C7A876", width=2)
        for tree_x, tree_y in self.trees:
            self._draw_tree(canvas, tree_x - cam_x, tree_y - cam_y)
        self._draw_farm(canvas, cam_x, cam_y, frame_count)
        for building in self.buildings:
            self._draw_building(
                canvas,
                building["x"] - cam_x,
                building["y"] - cam_y,
                building["w"],
                building["h"],
                building["roof"],
                building["wall"],
                building["label"],
            )
        drawables = []
        for cow in self.cows:
            drawables.append((cow["y"], "cow", cow))
        for npc in self.npcs:
            drawables.append((npc["y"], "npc", npc))
        drawables.append((player["y"], "player", None))
        drawables.sort(key=lambda item: item[0])
        for _, kind, obj in drawables:
            if kind == "cow":
                self._draw_cow(canvas, obj, cam_x, cam_y, frame_count)
            elif kind == "npc":
                marker = self._npc_marker(obj["id"], game)
                bob = math.sin(frame_count * 0.07 + obj.get("phase", 0.0)) * 2.0
                self._draw_character(
                    canvas,
                    obj["x"] - cam_x,
                    obj["y"] - cam_y,
                    obj["shirt"],
                    obj["hair"],
                    obj["skin"],
                    obj["name"],
                    bob,
                    marker,
                )
            else:
                bob = math.sin(player.get("step", 0.0)) * 2.5
                self._draw_character(
                    canvas,
                    player["x"] - cam_x,
                    player["y"] - cam_y,
                    "#E05A4E",
                    "#3E2723",
                    "#F2C9A0",
                    "player",
                    bob,
                    None,
                    True,
                )
        self._draw_nearby_ring(canvas, cam_x, cam_y, nearby)

    def _draw_home(self, canvas, cam_x, cam_y, player, game, frame_count, nearby):
        canvas.create_rectangle(0, 0, VIEW_W, VIEW_H, fill="#E9D3AE", outline="")
        for row in range(0, 760, 46):
            color = "#D9BE8C" if (row // 46) % 2 == 0 else "#CFAF7A"
            canvas.create_rectangle(0, row - cam_y, VIEW_W, row + 44 - cam_y, fill=color, outline="")
        canvas.create_rectangle(0, 0, VIEW_W, 40 - cam_y, fill="#7A4A2B", outline="")
        canvas.create_rectangle(0, 660 - cam_y, VIEW_W, 700 - cam_y, fill="#7A4A2B", outline="")
        canvas.create_rectangle(0, 0, 40 - cam_x, VIEW_H, fill="#7A4A2B", outline="")
        canvas.create_rectangle(1060 - cam_x, 0, VIEW_W, VIEW_H, fill="#7A4A2B", outline="")
        canvas.create_rectangle(470 - cam_x, 405 - cam_y, 630 - cam_x, 455 - cam_y, fill="#C97A5A", outline="#A85B3E", width=2)
        canvas.create_oval(470 - cam_x, 395 - cam_y, 630 - cam_x, 475 - cam_y, fill="#C97A5A", outline="#A85B3E", width=2)
        canvas.create_rectangle(440 - cam_x, 380 - cam_y, 620 - cam_x, 480 - cam_y, fill="#A97043", outline="#7A4A2B", width=3)
        canvas.create_oval(470 - cam_x, 390 - cam_y, 510 - cam_x, 420 - cam_y, fill="#F4E3C1", outline="")
        canvas.create_oval(555 - cam_x, 440 - cam_y, 595 - cam_x, 470 - cam_y, fill="#F4E3C1", outline="")
        self._draw_bed(canvas, 100 - cam_x, 120 - cam_y)
        self._draw_desk(canvas, 760 - cam_x, 180 - cam_y, frame_count)
        self._draw_bookshelf(canvas, 760 - cam_x, 420 - cam_y)
        self._draw_window(canvas, 420 - cam_x, 20 - cam_y)
        self._draw_window(canvas, 690 - cam_x, 20 - cam_y)
        canvas.create_rectangle(500 - cam_x, 660 - cam_y, 600 - cam_x, 700 - cam_y, fill="#8C5A34", outline="#5C3614", width=3)
        canvas.create_oval(582 - cam_x, 676 - cam_y, 590 - cam_x, 684 - cam_y, fill="#F6D98A", outline="")
        canvas.create_rectangle(160 - cam_x, 520 - cam_y, 220 - cam_x, 580 - cam_y, fill="#A97043", outline="#7A4A2B", width=2)
        canvas.create_oval(160 - cam_x, 500 - cam_y, 220 - cam_x, 560 - cam_y, fill="#4E9F3D", outline="#2F6B2A", width=2)
        bob = math.sin(player.get("step", 0.0)) * 2.5
        self._draw_character(
            canvas,
            player["x"] - cam_x,
            player["y"] - cam_y,
            "#E05A4E",
            "#3E2723",
            "#F2C9A0",
            "player",
            bob,
            None,
            True,
        )
        self._draw_nearby_ring(canvas, cam_x, cam_y, nearby)

    def _draw_water(self, canvas, cam_x, cam_y, frame_count):
        cx = 1450 - cam_x
        cy = 900 - cam_y
        canvas.create_oval(cx - 225, cy - 145, cx + 225, cy + 145, fill="#4A9E7A", outline="#3C7A5E", width=4)
        canvas.create_oval(cx - 210, cy - 130, cx + 210, cy + 130, fill=COLORS["water"], outline="")
        for index in range(4):
            offset = math.sin(frame_count * 0.04 + index) * 8
            canvas.create_line(cx - 150 + offset, cy - 60 + index * 36, cx + 90 + offset, cy - 60 + index * 36, fill="#A9E1EE", width=2)

    def _draw_farm(self, canvas, cam_x, cam_y, frame_count):
        canvas.create_rectangle(110 - cam_x, 800 - cam_y, 470 - cam_x, 1060 - cam_y, outline="#8C5230", width=4)
        for x in range(130, 470, 55):
            canvas.create_line(x - cam_x, 800 - cam_y, x - cam_x, 820 - cam_y, fill="#8C5230", width=4)
        for y in range(820, 1060, 55):
            canvas.create_line(110 - cam_x, y - cam_y, 130 - cam_x, y - cam_y, fill="#8C5230", width=4)
        canvas.create_rectangle(920 - cam_x, 840 - cam_y, 1180 - cam_x, 1000 - cam_y, outline="#8C5230", width=4)
        for x in range(940, 1180, 50):
            canvas.create_line(x - cam_x, 840 - cam_y, x - cam_x, 860 - cam_y, fill="#8C5230", width=4)
        for plot in self.plots:
            px = plot["x"] - cam_x
            py = plot["y"] - cam_y
            canvas.create_rectangle(px - 28, py - 18, px + 28, py + 22, fill=COLORS["soil"], outline=COLORS["soil_dark"], width=2)
            if plot["ripe"]:
                for offset in (-16, -6, 4, 14):
                    canvas.create_line(px + offset, py + 16, px + offset, py - 18, fill="#D8A838", width=2)
                    canvas.create_oval(px + offset - 4, py - 22, px + offset + 4, py - 10, fill="#F6D98A", outline="#D8A838")
            else:
                for offset in (-12, 0, 12):
                    canvas.create_line(px + offset, py + 12, px + offset, py - 2, fill="#6FBF52", width=2)
                    canvas.create_oval(px + offset - 4, py - 8, px + offset + 4, py, fill="#8BC34A", outline="")
        for cow in self.cows:
            if not cow["ready"]:
                pass

    def _draw_building(self, canvas, cx, cy, width, height, roof_color, wall_color, label):
        wall_top = cy - height // 2 + 38
        wall_bottom = cy + height // 2
        left = cx - width // 2
        right = cx + width // 2
        canvas.create_rectangle(left + 10, wall_bottom - 8, right + 10, wall_bottom + 16, fill="#C8B08A", outline="")
        canvas.create_rectangle(left, wall_top, right, wall_bottom, fill=wall_color, outline="#7A4A2B", width=3)
        canvas.create_polygon(
            left - 14,
            wall_top + 8,
            cx,
            cy - height // 2 - 10,
            right + 14,
            wall_top + 8,
            fill=roof_color,
            outline="#5C3614",
            width=3,
        )
        canvas.create_rectangle(cx - 22, wall_bottom - 46, cx + 22, wall_bottom, fill="#7A4A2B", outline="#5C3614", width=2)
        canvas.create_oval(cx + 12, wall_bottom - 26, cx + 18, wall_bottom - 20, fill="#F6D98A", outline="")
        for offset in (-width // 2 + 38, width // 2 - 38):
            canvas.create_rectangle(cx + offset - 18, wall_top + 24, cx + offset + 18, wall_top + 58, fill="#9FD3E8", outline="#5C3614", width=2)
            canvas.create_line(cx + offset, wall_top + 24, cx + offset, wall_top + 58, fill="#5C3614", width=2)
        self._draw_tag(canvas, cx, wall_top + 16, label, font(9, True), "#FDF3E1", "#5C3614", min_width=90, pad_y=4, border=2)

    def _draw_tag(self, canvas, x, y, value, text_font, fill, outline, min_width=0, pad_y=1, border=1):
        # Kotak diukur dari teksnya supaya tulisan tidak pernah keluar kotak.
        item = canvas.create_text(x, y, text=value, font=text_font, fill="#4A2511")
        left, top, right, bottom = canvas.bbox(item)
        half = max(min_width, right - left + 12) / 2
        box = canvas.create_rectangle(x - half, top - pad_y, x + half, bottom + pad_y, fill=fill, outline=outline, width=border)
        canvas.tag_lower(box, item)

    def _draw_tree(self, canvas, x, y):
        canvas.create_oval(x - 26, y + 6, x + 30, y + 22, fill="#4C9A39", outline="")
        canvas.create_rectangle(x - 6, y - 20, x + 6, y + 12, fill="#7A4A2B", outline="#5C3614")
        canvas.create_oval(x - 32, y - 58, x + 32, y + 6, fill="#4E9F3D", outline="#2F6B2A", width=2)
        canvas.create_oval(x - 22, y - 48, x + 10, y - 16, fill="#6FBF52", outline="")
        canvas.create_oval(x - 4, y - 54, x + 26, y - 22, fill="#5FAE45", outline="")

    def _draw_character(self, canvas, x, y, shirt, hair, skin, name, bob, marker=None, is_player=False):
        canvas.create_oval(x - 14, y + 8, x + 14, y + 18, fill="#4C9A39", outline="")
        canvas.create_rectangle(x - 8, y + 2 + bob, x - 2, y + 14 + bob, fill="#3E2723", outline="")
        canvas.create_rectangle(x + 2, y + 2 + bob, x + 8, y + 14 + bob, fill="#3E2723", outline="")
        canvas.create_rectangle(x - 10, y - 10 + bob, x + 10, y + 6 + bob, fill=shirt, outline="#2B1B12", width=2)
        canvas.create_line(x - 10, y - 4 + bob, x - 15, y + 4 + bob, fill=skin, width=3)
        canvas.create_line(x + 10, y - 4 + bob, x + 15, y + 4 + bob, fill=skin, width=3)
        canvas.create_oval(x - 10, y - 28 + bob, x + 10, y - 8 + bob, fill=skin, outline="#2B1B12", width=2)
        canvas.create_arc(x - 11, y - 31 + bob, x + 11, y - 13 + bob, start=0, extent=180, fill=hair, outline=hair)
        canvas.create_oval(x - 5, y - 20 + bob, x - 3, y - 18 + bob, fill="#2B1B12", outline="")
        canvas.create_oval(x + 3, y - 20 + bob, x + 5, y - 18 + bob, fill="#2B1B12", outline="")
        canvas.create_line(x - 3, y - 14 + bob, x + 3, y - 14 + bob, fill="#8C4A2B", width=1)
        label_color = "#F6D98A" if is_player else "#FFFFFF"
        self._draw_tag(canvas, x, y - 42 + bob, name, font(8, True), label_color, "#7A4A2B", min_width=44)
        if marker:
            canvas.create_oval(x - 13, y - 80 + bob, x + 13, y - 54 + bob, fill="#F6D98A", outline="#8C4A27", width=2)
            canvas.create_text(x, y - 67 + bob, text=marker, font=font(12, True), fill="#4A2511")

    def _draw_cow(self, canvas, cow, cam_x, cam_y, frame_count):
        x = cow["x"] - cam_x
        y = cow["y"] - cam_y
        bob = math.sin(frame_count * 0.06 + cow.get("phase", 0.0)) * 2
        canvas.create_oval(x - 24, y + 6, x + 24, y + 18, fill="#4C9A39", outline="")
        canvas.create_oval(x - 22, y - 12 + bob, x + 22, y + 12 + bob, fill="#FFFFFF", outline="#2B1B12", width=2)
        canvas.create_oval(x - 14, y - 8 + bob, x - 4, y + 4 + bob, fill="#2B1B12", outline="")
        canvas.create_oval(x + 4, y - 4 + bob, x + 14, y + 6 + bob, fill="#2B1B12", outline="")
        canvas.create_oval(x + 14, y - 10 + bob, x + 28, y + 4 + bob, fill="#F7C6C6", outline="#2B1B12", width=2)
        canvas.create_oval(x + 18, y - 4 + bob, x + 21, y - 1 + bob, fill="#2B1B12", outline="")
        if cow["ready"]:
            self._draw_tag(canvas, x, y - 30 + bob, "SUSU", font(8, True), "#F6D98A", "#7A4A2B", min_width=48)

    def _npc_marker(self, npc_id, game):
        stage = game.state.quest_stage
        if npc_id == "pak_rt":
            if stage == "not_started":
                return "!"
            if stage == "completed":
                return None
            return None
        if npc_id == "bu_warung":
            if game.quest_ready():
                return "!"
            if stage == "started":
                return "?"
            return None
        return None

    def _draw_nearby_ring(self, canvas, cam_x, cam_y, nearby):
        if not nearby:
            return
        x = nearby["x"] - cam_x
        y = nearby["y"] - cam_y
        canvas.create_oval(x - 30, y + 2, x + 30, y + 26, outline="#F6D98A", width=3)

    def _draw_bed(self, canvas, x, y):
        canvas.create_rectangle(x, y, x + 180, y + 220, fill="#8C5A34", outline="#5C3614", width=3)
        canvas.create_rectangle(x + 12, y + 24, x + 168, y + 208, fill="#FDF3E1", outline="#C7A876", width=2)
        canvas.create_rectangle(x + 24, y + 38, x + 156, y + 86, fill="#FFFFFF", outline="#D8C3A5")
        canvas.create_rectangle(x + 12, y + 96, x + 168, y + 208, fill="#C97A5A", outline="#A85B3E")
        for offset in range(0, 3):
            canvas.create_line(x + 20, y + 118 + offset * 28, x + 160, y + 118 + offset * 28, fill="#E29A7C", width=2)

    def _draw_desk(self, canvas, x, y, frame_count):
        canvas.create_rectangle(x, y, x + 190, y + 90, fill="#A97043", outline="#5C3614", width=3)
        canvas.create_rectangle(x + 14, y + 90, x + 32, y + 140, fill="#7A4A2B", outline="")
        canvas.create_rectangle(x + 158, y + 90, x + 176, y + 140, fill="#7A4A2B", outline="")
        canvas.create_rectangle(x + 34, y + 22, x + 92, y + 64, fill="#FDF3E1", outline="#7A4A2B", width=2)
        canvas.create_line(x + 44, y + 38, x + 82, y + 38, fill="#C7A876", width=2)
        canvas.create_line(x + 44, y + 48, x + 76, y + 48, fill="#C7A876", width=2)
        canvas.create_rectangle(x + 118, y + 52, x + 170, y + 70, fill="#F6D98A", outline="#8C4A27", width=2)
        canvas.create_oval(x + 140, y + 58, x + 148, y + 66, fill="#8C4A27", outline="")
        glow = 2 + math.sin(frame_count * 0.08) * 1.5
        canvas.create_oval(x + 134 - glow, y + 52 - glow, x + 154 + glow, y + 72 + glow, outline="#F6D98A", width=1)

    def _draw_bookshelf(self, canvas, x, y):
        canvas.create_rectangle(x, y, x + 190, y + 60, fill="#8C5A34", outline="#5C3614", width=3)
        canvas.create_rectangle(x + 8, y + 8, x + 182, y + 52, fill="#A97043", outline="")
        colors = ["#C0392B", "#3C7DBF", "#4E9F3D", "#D98324", "#8E44AD"]
        for index, color in enumerate(colors):
            canvas.create_rectangle(x + 18 + index * 20, y + 14, x + 30 + index * 20, y + 46, fill=color, outline="#5C3614")

    def _draw_window(self, canvas, x, y):
        canvas.create_rectangle(x, y, x + 170, y + 90, fill="#9FD3E8", outline="#5C3614", width=4)
        canvas.create_line(x + 85, y, x + 85, y + 90, fill="#5C3614", width=3)
        canvas.create_line(x, y + 45, x + 170, y + 45, fill="#5C3614", width=3)
        canvas.create_oval(x + 20, y + 12, x + 52, y + 34, fill="#FFFFFF", outline="")
        canvas.create_oval(x + 40, y + 8, x + 66, y + 30, fill="#FFFFFF", outline="")
