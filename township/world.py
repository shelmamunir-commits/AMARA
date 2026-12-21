import heapq
import json
import math
import os
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

CROPS = {
    "wheat": {"label": "Gandum", "icon": "wheat", "cost": 2, "duration": 45.0, "yield": 3, "xp": 6},
    "carrot": {"label": "Wortel", "icon": "carrot", "cost": 4, "duration": 60.0, "yield": 2, "xp": 8},
    "corn": {"label": "Jagung", "icon": "corn", "cost": 6, "duration": 75.0, "yield": 2, "xp": 10},
}

ITEM_LABELS = {
    "wheat": "Gandum",
    "carrot": "Wortel",
    "corn": "Jagung",
    "milk": "Susu",
    "egg": "Telur",
    "bread": "Roti",
    "cheese": "Keju",
    "cake": "Kue",
}

ITEM_ICONS = {
    "wheat": "wheat",
    "carrot": "carrot",
    "corn": "corn",
    "milk": "milk",
    "egg": "egg",
    "bread": "bread",
    "cheese": "cheese",
    "cake": "bread",
}

SELL_PRICES = {
    "wheat": 4,
    "carrot": 5,
    "corn": 7,
    "milk": 8,
    "egg": 6,
    "bread": 18,
    "cheese": 22,
    "cake": 34,
}

RECIPES = {
    "bread": {"label": "Roti", "icon": "bread", "ingredients": {"wheat": 2}, "duration": 28.0, "output": "bread", "amount": 1, "xp": 10},
    "cheese": {"label": "Keju", "icon": "cheese", "ingredients": {"milk": 2}, "duration": 36.0, "output": "cheese", "amount": 1, "xp": 12},
    "cake": {"label": "Kue", "icon": "bread", "ingredients": {"bread": 1, "milk": 1}, "duration": 55.0, "output": "cake", "amount": 1, "xp": 22},
}

ANIMALS = {
    "cow": {"label": "Sapi", "feed": "wheat", "product": "milk", "duration": 50.0, "amount": 2, "xp": 10},
    "chicken": {"label": "Ayam", "feed": "corn", "product": "egg", "duration": 38.0, "amount": 2, "xp": 8},
}

BUILD_CATALOG = {
    "plot": {"label": "Kebun Baru", "description": "4 petak tanah untuk menanam.", "cost": 120, "w": 2, "h": 2, "icon": "seed"},
    "coop": {"label": "Kandang Ayam", "description": "Tambahkan 2 ayam petelur.", "cost": 200, "w": 2, "h": 2, "icon": "egg"},
    "barn": {"label": "Kandang Sapi", "description": "Tambahkan 1 sapi penghasil susu.", "cost": 280, "w": 3, "h": 2, "icon": "milk"},
    "well": {"label": "Sumur Desa", "description": "Dekorasi air untuk mempercantik desa.", "cost": 90, "w": 1, "h": 1, "icon": "water"},
    "silo": {"label": "Lumbung", "description": "Penyimpanan hasil panen yang ikonik.", "cost": 190, "w": 2, "h": 2, "icon": "crate"},
}

# Objek tetap di peta, bukan barang katalog: tidak menambah pengeluaran koin
# dan tidak mengubah quest/ekonomi desa.
LIGHTHOUSE_KIND = "lighthouse"
LIGHTHOUSE_LABEL = "Menara Mercusuar"
LIGHTHOUSE_GX = 24.0
LIGHTHOUSE_GY = 21.0

QUEST_DEFS = [
    {"title": "Panen Pertama", "description": "Panen 3 gandum dari kebun.", "event": "harvest", "item": "wheat", "target": 3, "coins": 100, "xp": 40},
    {"title": "Susu Segar", "description": "Perah 2 susu dari sapi.", "event": "collect_animal", "item": "milk", "target": 2, "coins": 120, "xp": 50},
    {"title": "Pesanan Pertama", "description": "Kirim 1 pesanan di pasar.", "event": "deliver", "item": None, "target": 1, "coins": 160, "xp": 70},
    {"title": "Tukang Bangun", "description": "Bangun 1 bangunan baru.", "event": "build", "item": None, "target": 1, "coins": 200, "xp": 80},
]

ORDER_POOL = ["wheat", "carrot", "corn", "milk", "egg", "bread", "cheese", "cake"]


@dataclass
class Plot:
    gx: int
    gy: int
    crop: Optional[str] = None
    progress: float = 0.0
    ready: bool = False

    @property
    def stage(self) -> int:
        if self.crop is None:
            return 0
        if self.ready:
            return 3
        if self.progress < 0.34:
            return 0
        if self.progress < 0.67:
            return 1
        return 2

    def plant(self, crop: str) -> None:
        self.crop = crop
        self.progress = 0.0
        self.ready = False

    def update(self, dt: float) -> None:
        if self.crop is None or self.ready:
            return
        duration = CROPS[self.crop]["duration"]
        self.progress = min(1.0, self.progress + dt / duration)
        if self.progress >= 1.0:
            self.ready = True

    def clear(self) -> None:
        self.crop = None
        self.progress = 0.0
        self.ready = False

    def to_dict(self) -> Dict[str, Any]:
        return {"gx": self.gx, "gy": self.gy, "crop": self.crop, "progress": round(self.progress, 4), "ready": self.ready}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Plot":
        return cls(
            gx=int(data.get("gx", 0)),
            gy=int(data.get("gy", 0)),
            crop=data.get("crop"),
            progress=float(data.get("progress", 0.0)),
            ready=bool(data.get("ready", False)),
        )


@dataclass
class Animal:
    kind: str
    gx: int
    gy: int
    fed: bool = False
    progress: float = 0.0
    ready: bool = False
    variant: int = 0

    def feed(self) -> None:
        self.fed = True
        self.progress = 0.0
        self.ready = False

    def update(self, dt: float) -> None:
        if not self.fed or self.ready:
            return
        duration = ANIMALS[self.kind]["duration"]
        self.progress = min(1.0, self.progress + dt / duration)
        if self.progress >= 1.0:
            self.ready = True

    def collect(self) -> None:
        self.fed = False
        self.ready = False
        self.progress = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "gx": self.gx,
            "gy": self.gy,
            "fed": self.fed,
            "progress": round(self.progress, 4),
            "ready": self.ready,
            "variant": self.variant,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Animal":
        return cls(
            kind=str(data.get("kind", "cow")),
            gx=int(data.get("gx", 0)),
            gy=int(data.get("gy", 0)),
            fed=bool(data.get("fed", False)),
            progress=float(data.get("progress", 0.0)),
            ready=bool(data.get("ready", False)),
            variant=int(data.get("variant", 0)),
        )


@dataclass
class Building:
    kind: str
    gx: float
    gy: float
    w: int = 2
    h: int = 2
    recipe: Optional[str] = None
    progress: float = 0.0
    ready: bool = False

    def cover_cells(self) -> List[Tuple[int, int]]:
        start_x = int(math.floor(self.gx - (self.w - 1) / 2.0))
        start_y = int(math.floor(self.gy - (self.h - 1) / 2.0))
        return [(start_x + x, start_y + y) for x in range(self.w) for y in range(self.h)]

    def start(self, recipe: str) -> None:
        self.recipe = recipe
        self.progress = 0.0
        self.ready = False

    def update(self, dt: float) -> None:
        if self.recipe is None or self.ready:
            return
        duration = RECIPES[self.recipe]["duration"]
        self.progress = min(1.0, self.progress + dt / duration)
        if self.progress >= 1.0:
            self.ready = True

    def clear(self) -> None:
        self.recipe = None
        self.progress = 0.0
        self.ready = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "gx": self.gx,
            "gy": self.gy,
            "w": self.w,
            "h": self.h,
            "recipe": self.recipe,
            "progress": round(self.progress, 4),
            "ready": self.ready,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Building":
        return cls(
            kind=str(data.get("kind", "house")),
            gx=float(data.get("gx", 0.0)),
            gy=float(data.get("gy", 0.0)),
            w=int(data.get("w", 2)),
            h=int(data.get("h", 2)),
            recipe=data.get("recipe"),
            progress=float(data.get("progress", 0.0)),
            ready=bool(data.get("ready", False)),
        )


@dataclass
class Order:
    order_id: int
    items: Dict[str, int]
    coins: int
    xp: int
    time_left: float = 600.0

    def to_dict(self) -> Dict[str, Any]:
        return {"order_id": self.order_id, "items": dict(self.items), "coins": self.coins, "xp": self.xp, "time_left": round(self.time_left, 2)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        items = data.get("items", {})
        return cls(
            order_id=int(data.get("order_id", 0)),
            items={str(key): int(value) for key, value in items.items()},
            coins=int(data.get("coins", 0)),
            xp=int(data.get("xp", 0)),
            time_left=float(data.get("time_left", 600.0)),
        )


@dataclass
class Quest:
    title: str
    description: str
    event: str
    item: Optional[str]
    target: int
    coins: int
    xp: int
    progress: int = 0

    @property
    def complete(self) -> bool:
        return self.progress >= self.target


@dataclass
class Player:
    x: float = 9.0
    y: float = 13.0
    facing: str = "down"
    moving: bool = False
    phase: float = 0.0
    path: List[Tuple[int, int]] = field(default_factory=list)

    @property
    def cell(self) -> Tuple[int, int]:
        return int(round(self.x)), int(round(self.y))

    def to_dict(self) -> Dict[str, Any]:
        return {"x": round(self.x, 3), "y": round(self.y, 3), "facing": self.facing}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Player":
        return cls(x=float(data.get("x", 9.0)), y=float(data.get("y", 13.0)), facing=str(data.get("facing", "down")))


class Game:
    SIZE = 28
    SAVE_PATH = os.path.join("data", "township_save.json")

    def __init__(self, save_path: Optional[str] = None):
        self.save_path = save_path or self.SAVE_PATH
        self.tiles: List[List[str]] = []
        self.plots: List[Plot] = []
        self.animals: List[Animal] = []
        self.buildings: List[Building] = []
        self.trees: List[Tuple[int, int, int]] = []
        self.rocks: List[Tuple[int, int, int]] = []
        self.flowers: Dict[Tuple[int, int], int] = {}
        self.npcs: List[Dict[str, Any]] = []
        self.player = Player()
        self.inventory: Dict[str, int] = {}
        self.coins = 500
        self.gems = 5
        self.level = 1
        self.xp = 0
        self.hour = 8.0
        self.day = 1
        self.orders: List[Order] = []
        self.quest_index = 0
        self.quest_progress = 0
        self.seed_selected = "wheat"
        self.saved = False
        self.new_game()

    def new_game(self) -> None:
        self.tiles = []
        self.plots = []
        self.animals = []
        self.buildings = []
        self.trees = []
        self.rocks = []
        self.flowers = {}
        self.npcs = []
        self.player = Player()
        self.inventory = {item: 0 for item in ITEM_LABELS}
        self.coins = 500
        self.gems = 5
        self.level = 1
        self.xp = 0
        self.hour = 8.0
        self.day = 1
        self.orders = []
        self.quest_index = 0
        self.quest_progress = 0
        self.seed_selected = "wheat"
        self._generate_map()
        self._generate_orders()

    def _generate_map(self) -> None:
        center = (self.SIZE - 1) / 2.0
        for gy in range(self.SIZE):
            row = []
            for gx in range(self.SIZE):
                distance = math.hypot(gx - center, gy - center)
                if distance > 13.7:
                    row.append("water")
                elif distance > 12.7:
                    row.append("sand")
                else:
                    row.append("grass")
            self.tiles.append(row)
        pond_x = 21
        pond_y = 6
        for gy in range(self.SIZE):
            for gx in range(self.SIZE):
                distance = math.hypot(gx - pond_x, gy - pond_y)
                if distance <= 3.3:
                    self.tiles[gy][gx] = "water"
                elif distance <= 4.1 and self.tiles[gy][gx] == "grass":
                    self.tiles[gy][gx] = "sand"
        self.buildings = [
            Building("house", 7.0, 6.0, 3, 3),
            Building("barn", 10.0, 6.5, 3, 2),
            Building("market", 15.5, 8.5, 2, 2),
            Building("windmill", 12.5, 11.5, 2, 2),
            Building("coop", 6.5, 14.5, 2, 2),
            Building("well", 9.0, 10.0, 1, 1),
            Building("silo", 15.5, 5.5, 2, 2),
            Building(LIGHTHOUSE_KIND, LIGHTHOUSE_GX, LIGHTHOUSE_GY, 1, 1),
        ]
        self.plots = [Plot(8 + x, 9 + y) for x in range(3) for y in range(3)]
        self.animals = [
            Animal("cow", 13, 10, variant=0),
            Animal("cow", 15, 10, variant=1),
            Animal("chicken", 7, 13, variant=0),
            Animal("chicken", 9, 13, variant=1),
        ]
        self.npcs = [
            {"name": "Pak Tani", "role": "Petani", "gx": 13, "gy": 7, "variant": 1, "tip": "Klik kebun untuk menanam, lalu panen saat siap."},
            {"name": "Bu Sari", "role": "Pedagang", "gx": 17, "gy": 11, "variant": 2, "tip": "Pasar menerima pesanan. Kirim barang untuk koin."},
        ]
        tree_cells = [
            (3, 3), (4, 4), (3, 8), (2, 13), (4, 18), (5, 22), (9, 23), (13, 24),
            (18, 23), (22, 20), (24, 16), (24, 11), (22, 4), (18, 3), (14, 2), (9, 2),
            (6, 10), (17, 14), (20, 12), (19, 18), (15, 20), (11, 18), (3, 15), (24, 7),
        ]
        for index, (gx, gy) in enumerate(tree_cells):
            if self.tiles[gy][gx] == "grass":
                self.trees.append((gx, gy, index))
        rock_cells = [(19, 5), (22, 14), (17, 17), (5, 19), (2, 7), (10, 21), (23, 9), (14, 17)]
        for index, (gx, gy) in enumerate(rock_cells):
            if self.tiles[gy][gx] in ("grass", "sand"):
                self.rocks.append((gx, gy, index))
        rng = random.Random(12)
        for gy in range(self.SIZE):
            for gx in range(self.SIZE):
                if self.tiles[gy][gx] == "grass" and rng.random() < 0.045:
                    if not self.is_cell_blocked(gx, gy):
                        self.flowers[(gx, gy)] = rng.randrange(4)
        self._carve_paths([
            [(6, 8), (12, 8), (16, 8)],
            [(12, 8), (12, 16)],
            [(4, 12), (20, 12)],
            [(12, 12), (14, 12)],
            [(7, 8), (7, 9)],
            [(16, 9), (16, 12)],
            [(12, 16), (16, 16)],
            # Jalur ke mercusuar di bibir pantai, tanpa memindahkan objek ke laut.
            [(20, 12), (24, 20)],
        ])
        self.player.x = 9.0
        self.player.y = 13.0
        self.player.path = []
        if not self.walkable(int(self.player.x), int(self.player.y)):
            self.player.x, self.player.y = self.nearest_walkable(int(self.player.x), int(self.player.y))

    def _carve_paths(self, segments: List[List[Tuple[int, int]]]) -> None:
        for segment in segments:
            for start, end in zip(segment, segment[1:]):
                x1, y1 = start
                x2, y2 = end
                steps = max(abs(x2 - x1), abs(y2 - y1))
                for index in range(steps + 1):
                    ratio = index / max(1, steps)
                    gx = int(round(x1 + (x2 - x1) * ratio))
                    gy = int(round(y1 + (y2 - y1) * ratio))
                    if not (0 <= gx < self.SIZE and 0 <= gy < self.SIZE):
                        continue
                    if self.tiles[gy][gx] != "grass":
                        continue
                    reserved = self._reserved_cells()
                    if (gx, gy) in reserved:
                        continue
                    self.tiles[gy][gx] = "path"

    def _reserved_cells(self) -> Set[Tuple[int, int]]:
        reserved: Set[Tuple[int, int]] = set()
        for building in self.buildings:
            reserved.update(building.cover_cells())
        for plot in self.plots:
            reserved.add((plot.gx, plot.gy))
        for animal in self.animals:
            reserved.add((animal.gx, animal.gy))
        for gx, gy, _ in self.trees:
            reserved.add((gx, gy))
        for gx, gy, _ in self.rocks:
            reserved.add((gx, gy))
        for npc in self.npcs:
            reserved.add((int(npc["gx"]), int(npc["gy"])))
        return reserved

    def is_cell_blocked(self, gx: int, gy: int) -> bool:
        if not (0 <= gx < self.SIZE and 0 <= gy < self.SIZE):
            return True
        if self.tiles[gy][gx] == "water":
            return True
        for building in self.buildings:
            if (gx, gy) in building.cover_cells():
                return True
        for tx, ty, _ in self.trees:
            if (gx, gy) == (tx, ty):
                return True
        for rx, ry, _ in self.rocks:
            if (gx, gy) == (rx, ry):
                return True
        for npc in self.npcs:
            if (gx, gy) == (int(npc["gx"]), int(npc["gy"])):
                return True
        return False

    def walkable(self, gx: int, gy: int) -> bool:
        if not (0 <= gx < self.SIZE and 0 <= gy < self.SIZE):
            return False
        if self.tiles[gy][gx] == "water":
            return False
        return not self.is_cell_blocked(gx, gy)

    def nearest_walkable(self, gx: int, gy: int, radius: int = 6) -> Tuple[float, float]:
        best = None
        best_distance = 999.0
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                nx = gx + dx
                ny = gy + dy
                if self.walkable(nx, ny):
                    distance = math.hypot(dx, dy)
                    if distance < best_distance:
                        best_distance = distance
                        best = (float(nx), float(ny))
        if best is None:
            return 9.0, 13.0
        return best

    def find_path(self, start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
        if start == goal:
            return []
        if not self.walkable(goal[0], goal[1]):
            goal = (int(self.nearest_walkable(goal[0], goal[1])[0]), int(self.nearest_walkable(goal[0], goal[1])[1]))
        open_heap: List[Tuple[float, Tuple[int, int]]] = []
        heapq.heappush(open_heap, (0.0, start))
        came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
        cost_so_far: Dict[Tuple[int, int], float] = {start: 0.0}
        neighbors = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
        while open_heap:
            _, current = heapq.heappop(open_heap)
            if current == goal:
                break
            for dx, dy in neighbors:
                nxt = (current[0] + dx, current[1] + dy)
                if not self.walkable(nxt[0], nxt[1]):
                    continue
                if dx != 0 and dy != 0:
                    if not self.walkable(current[0] + dx, current[1]) or not self.walkable(current[0], current[1] + dy):
                        continue
                new_cost = cost_so_far[current] + (1.4142 if dx != 0 and dy != 0 else 1.0)
                if nxt not in cost_so_far or new_cost < cost_so_far[nxt]:
                    cost_so_far[nxt] = new_cost
                    priority = new_cost + self._heuristic(nxt, goal)
                    heapq.heappush(open_heap, (priority, nxt))
                    came_from[nxt] = current
        if goal not in came_from and goal != start:
            return []
        path = [goal]
        while path[-1] != start:
            if path[-1] not in came_from:
                return []
            path.append(came_from[path[-1]])
        path.reverse()
        return path[1:]

    @staticmethod
    def _heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> float:
        dx = abs(a[0] - b[0])
        dy = abs(a[1] - b[1])
        return max(dx, dy) + 0.4142 * min(dx, dy)

    def walk_to(self, gx: int, gy: int) -> bool:
        start = (int(round(self.player.x)), int(round(self.player.y)))
        target = (int(gx), int(gy))
        path = self.find_path(start, target)
        if not path and start != target:
            return False
        self.player.path = path
        if not path:
            self.player.moving = False
        return True

    def update_player(self, dt: float) -> None:
        if not self.player.path:
            self.player.moving = False
            self.player.phase += dt * 2.2
            return
        target = self.player.path[0]
        dx = target[0] - self.player.x
        dy = target[1] - self.player.y
        distance = math.hypot(dx, dy)
        if distance < 0.06:
            self.player.x = float(target[0])
            self.player.y = float(target[1])
            self.player.path.pop(0)
            if not self.player.path:
                self.player.moving = False
            return
        speed = 3.8
        step = min(speed * dt, distance)
        self.player.x += dx / distance * step
        self.player.y += dy / distance * step
        if abs(dx) > abs(dy):
            self.player.facing = "right" if dx > 0 else "left"
        else:
            self.player.facing = "down" if dy > 0 else "up"
        self.player.moving = True
        self.player.phase += dt * 9.0

    def update(self, dt: float) -> None:
        self.hour += dt * 0.1
        if self.hour >= 24.0:
            self.hour -= 24.0
            self.day += 1
        for plot in self.plots:
            plot.update(dt)
        for animal in self.animals:
            animal.update(dt)
        for building in self.buildings:
            building.update(dt)
        for order in self.orders:
            order.time_left = max(0.0, order.time_left - dt)
        self.update_player(dt)

    def plot_at(self, gx: int, gy: int) -> Optional[Plot]:
        for plot in self.plots:
            if (plot.gx, plot.gy) == (gx, gy):
                return plot
        return None

    def animal_at(self, gx: int, gy: int) -> Optional[Animal]:
        for animal in self.animals:
            if (animal.gx, animal.gy) == (gx, gy):
                return animal
        return None

    def npc_at(self, gx: int, gy: int) -> Optional[Dict[str, Any]]:
        for npc in self.npcs:
            if (int(npc["gx"]), int(npc["gy"])) == (gx, gy):
                return npc
        return None

    def building_at(self, gx: int, gy: int) -> Optional[Building]:
        for building in self.buildings:
            if (gx, gy) in building.cover_cells():
                return building
        return None

    def object_at(self, gx: int, gy: int) -> Optional[Tuple[str, Any]]:
        plot = self.plot_at(gx, gy)
        if plot is not None:
            return "plot", plot
        animal = self.animal_at(gx, gy)
        if animal is not None:
            return "animal", animal
        npc = self.npc_at(gx, gy)
        if npc is not None:
            return "npc", npc
        building = self.building_at(gx, gy)
        if building is not None:
            return "building", building
        return None

    def object_anchor(self, obj: Any) -> Tuple[float, float]:
        if isinstance(obj, Building):
            return obj.gx, obj.gy
        return float(obj.gx), float(obj.gy)

    def object_label(self, kind: str, obj: Any) -> str:
        if kind == "plot":
            if obj.crop is None:
                return "Kebun kosong"
            label = CROPS[obj.crop]["label"]
            if obj.ready:
                return "{} siap panen".format(label)
            return "{} - {}%".format(label, int(obj.progress * 100))
        if kind == "animal":
            label = ANIMALS[obj.kind]["label"]
            if obj.ready:
                return "{} siap diambil".format(label)
            if obj.fed:
                return "{} - {}%".format(label, int(obj.progress * 100))
            return "{} - beri {}".format(label, ITEM_LABELS[ANIMALS[obj.kind]["feed"]].lower())
        if kind == "building":
            labels = {"house": "Rumah", "barn": "Kandang Sapi", "market": "Pasar", "windmill": "Kincir Produksi", "coop": "Kandang Ayam", "well": "Sumur", "silo": "Lumbung", LIGHTHOUSE_KIND: LIGHTHOUSE_LABEL}
            return labels.get(obj.kind, obj.kind.title())
        if kind == "npc":
            return "{} - {}".format(obj.get("name", "Warga"), obj.get("role", ""))
        return ""

    def plant(self, plot: Plot, crop: str) -> Tuple[bool, str]:
        if plot.crop is not None:
            return False, "Petak ini sudah ditanami."
        if crop not in CROPS:
            return False, "Benih tidak dikenal."
        cost = CROPS[crop]["cost"]
        if self.coins < cost:
            return False, "Koin tidak cukup untuk membeli benih."
        self.coins -= cost
        plot.plant(crop)
        self.add_xp(2)
        return True, "{} ditanam.".format(CROPS[crop]["label"])

    def harvest(self, plot: Plot) -> Tuple[bool, str]:
        if plot.crop is None:
            return False, "Petak ini kosong."
        if not plot.ready:
            return False, "Tanaman belum siap dipanen."
        crop = plot.crop
        amount = CROPS[crop]["yield"]
        self.add_item(crop, amount)
        self.add_xp(CROPS[crop]["xp"])
        self.record_event("harvest", crop, amount)
        plot.clear()
        return True, "+{} {}".format(amount, CROPS[crop]["label"])

    def feed(self, animal: Animal) -> Tuple[bool, str]:
        if animal.ready:
            return False, "Hasil sudah siap diambil."
        if animal.fed:
            return False, "{} sedang menghasilkan.".format(ANIMALS[animal.kind]["label"])
        feed_item = ANIMALS[animal.kind]["feed"]
        if self.inventory.get(feed_item, 0) <= 0:
            return False, "Butuh {} untuk memberi makan.".format(ITEM_LABELS[feed_item])
        self.inventory[feed_item] -= 1
        animal.feed()
        self.add_xp(2)
        return True, "{} diberi makan.".format(ANIMALS[animal.kind]["label"])

    def collect_animal(self, animal: Animal) -> Tuple[bool, str]:
        if not animal.ready:
            return False, "Belum ada hasil untuk diambil."
        product = ANIMALS[animal.kind]["product"]
        amount = ANIMALS[animal.kind]["amount"]
        self.add_item(product, amount)
        self.add_xp(ANIMALS[animal.kind]["xp"])
        self.record_event("collect_animal", product, amount)
        animal.collect()
        return True, "+{} {}".format(amount, ITEM_LABELS[product])

    def start_production(self, building: Building, recipe: str) -> Tuple[bool, str]:
        if building.recipe is not None:
            return False, "Kincir sedang sibuk."
        if recipe not in RECIPES:
            return False, "Resep tidak dikenal."
        data = RECIPES[recipe]
        for item, amount in data["ingredients"].items():
            if self.inventory.get(item, 0) < amount:
                return False, "Bahan {} kurang.".format(ITEM_LABELS[item])
        for item, amount in data["ingredients"].items():
            self.inventory[item] -= amount
        building.start(recipe)
        self.add_xp(2)
        return True, "Produksi {} dimulai.".format(data["label"])

    def collect_production(self, building: Building) -> Tuple[bool, str]:
        if building.recipe is None or not building.ready:
            return False, "Belum ada hasil produksi."
        recipe = building.recipe
        data = RECIPES[recipe]
        self.add_item(data["output"], data["amount"])
        self.add_xp(data["xp"])
        self.record_event("craft", data["output"], data["amount"])
        building.clear()
        return True, "+{} {}".format(data["amount"], data["label"])

    def create_order(self, order_id: int) -> Order:
        rng = random.Random()
        item_count = rng.choice([1, 1, 2])
        items: Dict[str, int] = {}
        for item in rng.sample(ORDER_POOL, item_count):
            items[item] = rng.randint(2, 5)
        coins = 30
        for item, amount in items.items():
            coins += int(SELL_PRICES[item] * amount * 1.55)
        xp = 12 + sum(items.values()) * 3
        return Order(order_id, items, coins, xp)

    def _generate_orders(self) -> None:
        self.orders = [self.create_order(index + 1) for index in range(3)]

    def deliver_order(self, order_id: int) -> Tuple[bool, str]:
        order = next((item for item in self.orders if item.order_id == order_id), None)
        if order is None:
            return False, "Pesanan tidak ditemukan."
        for item, amount in order.items.items():
            if self.inventory.get(item, 0) < amount:
                return False, "Barang pesanan belum lengkap."
        for item, amount in order.items.items():
            self.inventory[item] -= amount
        self.coins += order.coins
        self.add_xp(order.xp)
        self.record_event("deliver", None, 1)
        index = self.orders.index(order)
        self.orders[index] = self.create_order(order.order_id + 100)
        return True, "+{} koin, +{} XP".format(order.coins, order.xp)

    def sell_item(self, item: str) -> Tuple[bool, str]:
        if self.inventory.get(item, 0) <= 0:
            return False, "Tidak ada barang untuk dijual."
        price = SELL_PRICES.get(item, 0)
        self.inventory[item] -= 1
        self.coins += price
        return True, "+{} koin dari {}".format(price, ITEM_LABELS.get(item, item))

    def add_item(self, item: str, amount: int) -> None:
        self.inventory[item] = self.inventory.get(item, 0) + amount

    def add_xp(self, amount: int) -> int:
        self.xp += amount
        gained = 0
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.gems += 1
            gained += 1
        return gained

    @property
    def xp_to_next(self) -> int:
        return 100 + (self.level - 1) * 60

    @property
    def current_quest(self) -> Optional[Quest]:
        if self.quest_index >= len(QUEST_DEFS):
            return None
        data = QUEST_DEFS[self.quest_index]
        return Quest(
            title=data["title"],
            description=data["description"],
            event=data["event"],
            item=data["item"],
            target=data["target"],
            coins=data["coins"],
            xp=data["xp"],
            progress=self.quest_progress,
        )

    def record_event(self, event: str, item: Optional[str], amount: int) -> None:
        quest = self.current_quest
        if quest is None or quest.complete:
            return
        if quest.event != event:
            return
        if quest.item is not None and quest.item != item:
            return
        self.quest_progress += amount

    def claim_quest(self) -> Tuple[bool, str]:
        quest = self.current_quest
        if quest is None:
            return False, "Semua misi selesai."
        if not quest.complete:
            return False, "Misi belum selesai."
        self.coins += quest.coins
        levels = self.add_xp(quest.xp)
        self.quest_index += 1
        self.quest_progress = 0
        message = "+{} koin, +{} XP".format(quest.coins, quest.xp)
        if levels:
            message += ", naik level!"
        return True, message

    def can_place(self, kind: str, gx: int, gy: int) -> bool:
        if kind not in BUILD_CATALOG:
            return False
        data = BUILD_CATALOG[kind]
        w = data["w"]
        h = data["h"]
        start_x = int(gx - w // 2)
        start_y = int(gy - h // 2)
        for dy in range(h):
            for dx in range(w):
                cx = start_x + dx
                cy = start_y + dy
                if not (0 <= cx < self.SIZE and 0 <= cy < self.SIZE):
                    return False
                if self.tiles[cy][cx] != "grass":
                    return False
                if (cx, cy) in self._reserved_cells():
                    return False
                if any((cx, cy) == (plot.gx, plot.gy) for plot in self.plots):
                    return False
        return True

    def place_building(self, kind: str, gx: int, gy: int) -> Tuple[bool, str]:
        if kind not in BUILD_CATALOG:
            return False, "Bangunan tidak dikenal."
        data = BUILD_CATALOG[kind]
        if self.coins < data["cost"]:
            return False, "Koin tidak cukup."
        if not self.can_place(kind, gx, gy):
            return False, "Tidak bisa membangun di sini."
        w = data["w"]
        h = data["h"]
        start_x = int(gx - w // 2)
        start_y = int(gy - h // 2)
        cells = [(start_x + dx, start_y + dy) for dx in range(w) for dy in range(h)]
        self.coins -= data["cost"]
        if kind == "plot":
            for cx, cy in cells:
                self.plots.append(Plot(cx, cy))
        else:
            center_x = start_x + (w - 1) / 2.0
            center_y = start_y + (h - 1) / 2.0
            self.buildings.append(Building(kind, center_x, center_y, w, h))
            if kind == "coop":
                for index, cell in enumerate(self._free_cells_near(cells, 2)):
                    if index >= 2:
                        break
                    self.animals.append(Animal("chicken", cell[0], cell[1], variant=index))
            elif kind == "barn":
                free = self._free_cells_near(cells, 2)
                if free:
                    self.animals.append(Animal("cow", free[0][0], free[0][1], variant=2))
        for cell in cells:
            self.flowers.pop(cell, None)
        self.add_xp(10)
        self.record_event("build", kind, 1)
        return True, "{} dibangun.".format(data["label"])

    def _free_cells_near(self, cells: List[Tuple[int, int]], radius: int) -> List[Tuple[int, int]]:
        occupied = set(cells) | self._reserved_cells()
        result = []
        center_x = sum(cell[0] for cell in cells) / len(cells)
        center_y = sum(cell[1] for cell in cells) / len(cells)
        candidates = []
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                cx = int(round(center_x + dx))
                cy = int(round(center_y + dy))
                if (cx, cy) in occupied:
                    continue
                if self.walkable(cx, cy):
                    candidates.append((abs(dx) + abs(dy), cx, cy))
        candidates.sort()
        for _, cx, cy in candidates:
            if (cx, cy) not in result:
                result.append((cx, cy))
        return result

    def available_orders(self) -> List[Order]:
        return list(self.orders)

    def save(self) -> None:
        directory = os.path.dirname(self.save_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        data = {
            "version": 1,
            "player": self.player.to_dict(),
            "inventory": dict(self.inventory),
            "coins": self.coins,
            "gems": self.gems,
            "level": self.level,
            "xp": self.xp,
            "hour": round(self.hour, 3),
            "day": self.day,
            "plots": [plot.to_dict() for plot in self.plots],
            "animals": [animal.to_dict() for animal in self.animals],
            "buildings": [building.to_dict() for building in self.buildings],
            "orders": [order.to_dict() for order in self.orders],
            "quest_index": self.quest_index,
            "quest_progress": self.quest_progress,
            "seed_selected": self.seed_selected,
        }
        temporary = self.save_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(temporary, self.save_path)
        self.saved = True

    def has_save(self) -> bool:
        return os.path.exists(self.save_path)

    def load(self) -> bool:
        if not os.path.exists(self.save_path):
            return False
        with open(self.save_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        self.new_game()
        self.player = Player.from_dict(data.get("player", {}))
        inventory = data.get("inventory", {})
        for item in ITEM_LABELS:
            self.inventory[item] = int(inventory.get(item, 0))
        self.coins = int(data.get("coins", 500))
        self.gems = int(data.get("gems", 5))
        self.level = int(data.get("level", 1))
        self.xp = int(data.get("xp", 0))
        self.hour = float(data.get("hour", 8.0))
        self.day = int(data.get("day", 1))
        plots = data.get("plots")
        if isinstance(plots, list):
            self.plots = [Plot.from_dict(item) for item in plots if isinstance(item, dict)]
        animals = data.get("animals")
        if isinstance(animals, list):
            self.animals = [Animal.from_dict(item) for item in animals if isinstance(item, dict)]
        buildings = data.get("buildings")
        if isinstance(buildings, list):
            self.buildings = [Building.from_dict(item) for item in buildings if isinstance(item, dict)]
        # Simpanan lama tidak punya menara: tetap pasang agar fitur tidak hilang.
        if not any(building.kind == LIGHTHOUSE_KIND for building in self.buildings):
            self.buildings.append(Building(LIGHTHOUSE_KIND, LIGHTHOUSE_GX, LIGHTHOUSE_GY, 1, 1))
        orders = data.get("orders")
        if isinstance(orders, list) and orders:
            self.orders = [Order.from_dict(item) for item in orders if isinstance(item, dict)]
        self.quest_index = int(data.get("quest_index", 0))
        self.quest_progress = int(data.get("quest_progress", 0))
        self.seed_selected = str(data.get("seed_selected", "wheat"))
        self.player.path = []
        if not self.walkable(int(round(self.player.x)), int(round(self.player.y))):
            self.player.x, self.player.y = self.nearest_walkable(int(round(self.player.x)), int(round(self.player.y)))
        return True

    def time_label(self) -> str:
        hour = int(self.hour) % 24
        minute = int((self.hour - int(self.hour)) * 60)
        return "{:02d}:{:02d}".format(hour, minute)

    def is_night(self) -> bool:
        return self.hour < 6.0 or self.hour >= 19.0
