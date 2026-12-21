import math
import random
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

import pygame

from models.emergency_report import SilentEmergencyAlert
from models.support_partner import LocationCoordinate
from services.audio_capture import AmbientAudioRecorder
from services.security_manager import AmaraSessionController
from township import art
from township.safe_room import JournalLock, SafeRoom
from township.theme import (
    COLORS,
    FPS,
    HEIGHT,
    WIDTH,
    button,
    draw_icon,
    draw_progress,
    fit_size,
    get_font,
    panel,
    text,
    text_width,
    wrap_text,
)
from township.world import (
    ANIMALS,
    BUILD_CATALOG,
    CROPS,
    ITEM_ICONS,
    ITEM_LABELS,
    RECIPES,
    SELL_PRICES,
    Animal,
    Building,
    Game,
    LIGHTHOUSE_KIND,
    Order,
    Plot,
)

SILENT_ALERT_TOAST = "Gandum siap di panen"
# Nama lama dipertahankan agar test/pemanggil existing tidak rusak.
LIGHTHOUSE_TOAST = SILENT_ALERT_TOAST


@dataclass
class UIButton:
    rect: pygame.Rect
    label: str
    action: Callable[[], None]
    color: Tuple[int, int, int]
    icon: Optional[str] = None
    disabled: bool = False


@dataclass
class Floater:
    value: str
    x: float
    y: float
    life: float
    max_life: float
    color: Tuple[int, int, int]


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    radius: float


class App:
    def __init__(
        self,
        save_path: Optional[str] = None,
        storage_dir: str = "data",
        audio_recorder: Optional[AmbientAudioRecorder] = None,
    ) -> None:
        pygame.init()
        pygame.display.set_caption("AMARA Township")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = Game(save_path)
        self.controller = AmaraSessionController(primary_pin="250826", duress_pin="911911", storage_dir=storage_dir)
        self.safe_room = SafeRoom(self, self.controller, self.game)
        self.journal_lock = JournalLock(self, self.controller)
        self.running = True
        self.mode = "title"
        self.started = False
        self.time = 0.0
        self.zoom = 0.82
        self.camera_x = -120.0
        self.camera_y = 548.0
        self.mouse_pos = (WIDTH // 2, HEIGHT // 2)
        self.hover_tile: Optional[Tuple[int, int]] = None
        self.buttons: List[UIButton] = []
        self.modal: Optional[str] = None
        self.build_kind: Optional[str] = None
        self.pending: Optional[Dict[str, Any]] = None
        self.dialogue = ""
        self.dialogue_timer = 0.0
        self.toast_text = ""
        self.toast_timer = 0.0
        # Laporan senyap dari mercusuar tinggal di memori: tidak membuka vault,
        # tidak mengirim apa pun, dan tidak menambah catatan sensitif ke disk.
        self.silent_reports: List[Dict[str, Any]] = []
        self.lighthouse_flash = 0.0
        self.sun_flash = 0.0
        self.audio_recorder = audio_recorder or AmbientAudioRecorder(data_dir=storage_dir)
        self.audio_handles: List[Any] = []
        self.last_audio_error = ""
        self.floaters: List[Floater] = []
        self.sparks: List[Spark] = []
        self.selected_seed = "wheat"
        self.dragging = False
        self.last_mouse = (0, 0)
        self.autosave_timer = 0.0
        self.clouds = [
            {"x": 140.0, "y": 96.0, "speed": 9.0, "scale": 1.0, "alpha": 120},
            {"x": 560.0, "y": 62.0, "speed": 6.0, "scale": 0.72, "alpha": 95},
            {"x": 940.0, "y": 128.0, "speed": 11.0, "scale": 1.18, "alpha": 105},
            {"x": 1180.0, "y": 74.0, "speed": 7.0, "scale": 0.86, "alpha": 90},
        ]
        self.set_window_icon()
        self.focus_player()

    def set_window_icon(self) -> None:
        icon = pygame.Surface((64, 64), pygame.SRCALPHA)
        pygame.draw.circle(icon, COLORS["gold_dark"], (32, 35), 28)
        pygame.draw.circle(icon, COLORS["gold"], (32, 32), 28)
        pygame.draw.circle(icon, COLORS["gold_light"], (23, 22), 10)
        text(icon, "A", (32, 32), 38, COLORS["cream"], bold=True, anchor="center")
        pygame.display.set_icon(icon)

    def run(self) -> None:
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
                self.handle_events()
                self.update(dt)
                self.render()
                pygame.display.flip()
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        if self.started:
            try:
                self.game.save()
            except OSError:
                pass
        pygame.quit()

    def toast(self, value: str) -> None:
        self.toast_text = value
        self.toast_timer = 3.4

    def emit_silent_alert(self, audio_ref: Optional[str] = None) -> Dict[str, Any]:
        """Buat silent report di memori; tidak membuka vault dan tidak mengirim."""
        alert = SilentEmergencyAlert(
            location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
            audio_snippet_ref=audio_ref or "",
            simulated=True,
        )
        payload = alert.execute_protocol()
        self.silent_reports.append(payload)
        return payload

    def activate_lighthouse(self, building: Building) -> None:
        """Menara: silent report + umpan balik diegetik di peta."""
        self.emit_silent_alert()
        self.lighthouse_flash = 1.0
        sx, sy = self.project(building.gx, building.gy)
        self.spawn_burst(sx, sy - 96 * self.zoom, COLORS["gold_light"], 24)
        self.toast(SILENT_ALERT_TOAST)

    def trigger_sun_alert(self) -> None:
        """Matahari di title screen: pemicu cepat yang sama dengan menara."""
        audio_ref = None
        try:
            handle = self.audio_recorder.start()
            self.audio_handles.append(handle)
            audio_ref = handle.filename
        except Exception as error:
            # Fallback terakhir: laporan tetap dibuat walau penulisan file gagal.
            self.last_audio_error = "{}: {}".format(type(error).__name__, error)
        self.emit_silent_alert(audio_ref=audio_ref)
        self.sun_flash = 1.0
        self.spawn_burst(1060, 118, COLORS["gold_light"], 24)
        self.toast(SILENT_ALERT_TOAST)

    def focus_player(self) -> None:
        iso_x, iso_y = self.iso_point(self.game.player.x, self.game.player.y)
        self.camera_x = iso_x
        self.camera_y = iso_y - 18.0
        self.clamp_camera()

    def iso_point(self, gx: float, gy: float) -> Tuple[float, float]:
        return (gx - gy) * art.TILE_W * 0.5, (gx + gy) * art.TILE_H * 0.5

    def project(self, gx: float, gy: float) -> Tuple[float, float]:
        iso_x, iso_y = self.iso_point(gx, gy)
        return (
            WIDTH * 0.5 + (iso_x - self.camera_x) * self.zoom,
            HEIGHT * 0.5 + (iso_y - self.camera_y) * self.zoom,
        )

    def screen_to_tile(self, mx: float, my: float) -> Tuple[int, int]:
        iso_x = (mx - WIDTH * 0.5) / self.zoom + self.camera_x
        iso_y = (my - HEIGHT * 0.5) / self.zoom + self.camera_y
        gx = iso_y / art.TILE_H + iso_x / art.TILE_W
        gy = iso_y / art.TILE_H - iso_x / art.TILE_W
        return int(round(gx)), int(round(gy))

    def clamp_camera(self) -> None:
        self.camera_x = max(-1120.0, min(1120.0, self.camera_x))
        self.camera_y = max(120.0, min(1180.0, self.camera_y))

    def start_new_game(self) -> None:
        self.game.new_game()
        self.started = True
        self.mode = "game"
        self.modal = None
        self.build_kind = None
        self.pending = None
        self.dialogue = ""
        self.selected_seed = self.game.seed_selected
        self.focus_player()
        self.toast("Selamat datang di desa AMARA.")

    def continue_game(self) -> None:
        if self.game.load():
            self.started = True
            self.mode = "game"
            self.modal = None
            self.build_kind = None
            self.pending = None
            self.dialogue = ""
            self.selected_seed = self.game.seed_selected
            self.focus_player()
            self.toast("Petualangan dilanjutkan.")
        else:
            self.toast("Belum ada simpanan permainan.")

    def return_to_title(self) -> None:
        if self.started:
            self.save_game(False)
        self.safe_room.on_close()
        self.controller.lock()
        self.mode = "title"
        self.modal = None
        self.build_kind = None
        self.pending = None
        self.dialogue = ""
        self.buttons = []

    def save_game(self, notify: bool = True) -> None:
        try:
            self.game.save()
            if notify:
                self.toast("Permainan tersimpan.")
        except OSError:
            if notify:
                self.toast("Gagal menyimpan permainan.")

    def open_journal(self) -> None:
        self.pending = None
        self.dialogue = ""
        self.journal_lock.reset()
        self.modal = "journal_pin"

    def cancel_journal(self) -> None:
        self.journal_lock.reset()
        self.modal = None

    def enter_safe_room(self) -> None:
        if not self.controller.is_unlocked:
            self.cancel_journal()
            return
        self.modal = "safe_room"
        self.safe_room.on_open()

    def enter_decoy(self) -> None:
        self.modal = "decoy"
        self.safe_room.on_open()

    def close_private(self, message: Optional[str] = None) -> None:
        if self.modal in ("safe_room", "decoy"):
            self.safe_room.on_close()
        self.controller.lock()
        self.modal = None
        if message:
            self.toast(message)

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.handle_key(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.handle_mouse_down(event)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button in (2, 3):
                    self.dragging = False
            elif event.type == pygame.MOUSEMOTION:
                self.handle_mouse_motion(event)
            elif event.type == pygame.MOUSEWHEEL:
                self.handle_wheel(event)

    def handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            if self.build_kind is not None:
                self.build_kind = None
                self.toast("Mode bangun dibatalkan.")
            elif self.modal in ("safe_room", "decoy"):
                self.close_private()
            elif self.modal == "journal_pin":
                self.cancel_journal()
            elif self.modal is not None:
                self.modal = None
            elif self.mode == "game":
                self.modal = "help"
            else:
                self.running = False
            return
        if self.mode == "title":
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.game.has_save():
                    self.continue_game()
                else:
                    self.start_new_game()
            return
        if self.modal == "journal_pin":
            self.journal_lock.handle_key(event)
            return
        if self.modal == "safe_room":
            self.safe_room.handle_key(event)
            return
        if self.modal == "decoy":
            return
        if event.key == pygame.K_F1:
            self.modal = "help"
            return
        if self.modal is not None:
            return
        if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            crops = list(CROPS.keys())
            index = event.key - pygame.K_1
            if index < len(crops):
                self.select_seed(crops[index])
        elif event.key == pygame.K_b:
            self.modal = "build"
        elif event.key == pygame.K_m:
            self.modal = "market"
        elif event.key == pygame.K_p:
            self.modal = "production"
        elif event.key == pygame.K_f:
            self.focus_player()
        elif event.key == pygame.K_j:
            self.open_journal()
        elif event.key == pygame.K_h:
            self.modal = "help"

    def handle_mouse_down(self, event: pygame.event.Event) -> None:
        self.mouse_pos = event.pos
        if event.button == 1:
            if self.handle_button_click(event.pos):
                return
            if self.modal is not None:
                return
            if self.mode == "game":
                self.handle_world_click(event.pos)
        elif event.button in (2, 3):
            self.dragging = True
            self.last_mouse = event.pos

    def handle_mouse_motion(self, event: pygame.event.Event) -> None:
        self.mouse_pos = event.pos
        if self.dragging:
            dx = event.pos[0] - self.last_mouse[0]
            dy = event.pos[1] - self.last_mouse[1]
            self.camera_x -= dx / self.zoom
            self.camera_y -= dy / self.zoom
            self.clamp_camera()
            self.last_mouse = event.pos
        self.update_hover(event.pos)

    def handle_wheel(self, event: pygame.event.Event) -> None:
        if self.mode != "game" or self.modal is not None:
            return
        mx, my = pygame.mouse.get_pos()
        old_zoom = self.zoom
        factor = 1.11 if event.y > 0 else 0.9
        new_zoom = max(0.52, min(1.42, old_zoom * factor))
        if abs(new_zoom - old_zoom) < 0.0001:
            return
        iso_x = (mx - WIDTH * 0.5) / old_zoom + self.camera_x
        iso_y = (my - HEIGHT * 0.5) / old_zoom + self.camera_y
        self.camera_x = iso_x - (mx - WIDTH * 0.5) / new_zoom
        self.camera_y = iso_y - (my - HEIGHT * 0.5) / new_zoom
        self.zoom = new_zoom
        self.clamp_camera()

    def update_hover(self, pos: Tuple[int, int]) -> None:
        if self.mode != "game" or self.modal is not None:
            self.hover_tile = None
            return
        if pos[1] < 92 or pos[1] > HEIGHT - 96:
            self.hover_tile = None
            return
        if pos[0] > WIDTH - 370 and pos[1] < 300:
            self.hover_tile = None
            return
        gx, gy = self.screen_to_tile(pos[0], pos[1])
        if 0 <= gx < self.game.SIZE and 0 <= gy < self.game.SIZE:
            self.hover_tile = (gx, gy)
        else:
            self.hover_tile = None

    def handle_button_click(self, pos: Tuple[int, int]) -> bool:
        for item in reversed(self.buttons):
            if item.rect.collidepoint(pos):
                if not item.disabled:
                    item.action()
                return True
        return False

    def handle_world_click(self, pos: Tuple[int, int]) -> None:
        gx, gy = self.screen_to_tile(pos[0], pos[1])
        if not (0 <= gx < self.game.SIZE and 0 <= gy < self.game.SIZE):
            return
        if self.build_kind is not None:
            self.place_building(gx, gy)
            return
        self.interact_tile(gx, gy)

    def select_seed(self, crop: str) -> None:
        self.selected_seed = crop
        self.game.seed_selected = crop
        self.toast("Benih dipilih: {}.".format(CROPS[crop]["label"]))

    def place_building(self, gx: int, gy: int) -> None:
        kind = self.build_kind
        if kind is None:
            return
        success, message = self.game.place_building(kind, gx, gy)
        if success:
            sx, sy = self.project(gx, gy)
            self.spawn_burst(sx, sy, COLORS["gold_light"], 16)
            self.spawn_float(message, sx, sy - 24)
            self.build_kind = None
            self.modal = None
        self.toast(message)

    def interact_tile(self, gx: int, gy: int) -> None:
        obj = self.game.object_at(gx, gy)
        if obj is None:
            if self.game.walkable(gx, gy):
                if not self.game.walk_to(gx, gy):
                    self.toast("Tidak ada jalan ke sana.")
            else:
                self.toast("Tidak bisa berjalan ke sana.")
            return
        kind, target = obj
        destination = self.interaction_destination(kind, target)
        if destination is None:
            self.toast("Tidak ada jalan menuju objek itu.")
            return
        if not self.game.walk_to(int(destination[0]), int(destination[1])):
            if self.player_distance_to(kind, target) > 1.7:
                self.toast("Tidak ada jalan menuju objek itu.")
                return
        self.pending = {
            "kind": kind,
            "target": target,
            "tx": destination[0],
            "ty": destination[1],
        }
        self.dialogue = ""

    def interaction_destination(self, kind: str, target: Any) -> Optional[Tuple[float, float]]:
        if kind == "building":
            cells = target.cover_cells()
        elif kind == "npc":
            cells = [(int(target["gx"]), int(target["gy"]))]
        else:
            cells = [(int(round(target.gx)), int(round(target.gy)))]
        occupied = set(cells)
        candidates: List[Tuple[float, Tuple[int, int]]] = []
        px, py = self.game.player.x, self.game.player.y
        for cx, cy in cells:
            for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                nx = cx + dx
                ny = cy + dy
                if (nx, ny) in occupied:
                    continue
                if self.game.walkable(nx, ny):
                    candidates.append((math.hypot(nx - px, ny - py), (nx, ny)))
        if not candidates:
            fallback = self.game.nearest_walkable(cells[0][0], cells[0][1], 4)
            if fallback is not None:
                return fallback
            return None
        candidates.sort()
        return float(candidates[0][1][0]), float(candidates[0][1][1])

    def player_distance_to(self, kind: str, target: Any) -> float:
        if kind == "building":
            points = target.cover_cells()
            return min(math.hypot(self.game.player.x - x, self.game.player.y - y) for x, y in points)
        if kind == "npc":
            return math.hypot(self.game.player.x - target["gx"], self.game.player.y - target["gy"])
        return math.hypot(self.game.player.x - target.gx, self.game.player.y - target.gy)

    def resolve_pending(self) -> None:
        if self.pending is None:
            return
        if self.game.player.path:
            return
        kind = self.pending["kind"]
        target = self.pending["target"]
        distance = self.player_distance_to(kind, target)
        if distance > 1.75:
            self.pending = None
            return
        self.pending = None
        self.execute_action(kind, target)

    def execute_action(self, kind: str, target: Any) -> None:
        if kind == "plot":
            self.do_plot(target)
        elif kind == "animal":
            self.do_animal(target)
        elif kind == "npc":
            self.dialogue = target.get("tip", "Halo, warga desa!")
            self.dialogue_timer = 5.0
        elif kind == "building":
            self.do_building(target)

    def do_plot(self, plot: Plot) -> None:
        sx, sy = self.project(plot.gx, plot.gy)
        if plot.crop is None:
            success, message = self.game.plant(plot, self.selected_seed)
            if success:
                self.spawn_float(message, sx, sy - 18)
                self.spawn_burst(sx, sy - 8, COLORS["green_light"], 10)
        elif plot.ready:
            success, message = self.game.harvest(plot)
            if success:
                self.spawn_float(message, sx, sy - 22)
                self.spawn_burst(sx, sy - 14, COLORS["gold_light"], 16)
        else:
            success = False
            message = self.game.object_label("plot", plot)
        self.toast(message)

    def do_animal(self, animal: Animal) -> None:
        sx, sy = self.project(animal.gx, animal.gy)
        if animal.ready:
            success, message = self.game.collect_animal(animal)
            if success:
                self.spawn_float(message, sx, sy - 42)
                self.spawn_burst(sx, sy - 30, COLORS["gold_light"], 14)
        elif not animal.fed:
            success, message = self.game.feed(animal)
            if success:
                self.spawn_float(message, sx, sy - 42)
                self.spawn_burst(sx, sy - 30, COLORS["green_light"], 8)
        else:
            success = False
            message = self.game.object_label("animal", animal)
        self.toast(message)

    def do_building(self, building: Building) -> None:
        sx, sy = self.project(building.gx, building.gy)
        if building.kind == LIGHTHOUSE_KIND:
            self.activate_lighthouse(building)
            return
        if building.kind == "market":
            self.modal = "market"
        elif building.kind == "windmill":
            self.modal = "production"
        elif building.kind == "house":
            self.open_journal()
        elif building.kind == "coop":
            self.dialogue = "Kandang ayam. Beri jagung lalu ambil telur."
            self.dialogue_timer = 4.0
        elif building.kind == "barn":
            self.dialogue = "Kandang sapi. Beri gandum lalu perah susu."
            self.dialogue_timer = 4.0
        elif building.kind == "well":
            self.dialogue = "Sumur desa. Airnya menyegarkan kebun."
            self.dialogue_timer = 4.0
        elif building.kind == "silo":
            self.dialogue = "Lumbung hasil panen. Simpan panenmu untuk pesanan."
            self.dialogue_timer = 4.0
        self.spawn_burst(sx, sy - 20, COLORS["cream"], 6)

    def spawn_float(self, value: str, sx: float, sy: float, color: Tuple[int, int, int] = COLORS["gold_light"]) -> None:
        self.floaters.append(Floater(value, sx, sy, 1.5, 1.5, color))

    def spawn_burst(self, sx: float, sy: float, color: Tuple[int, int, int], count: int = 10) -> None:
        for index in range(count):
            angle = random.uniform(-math.pi, 0.0)
            speed = random.uniform(28.0, 92.0)
            self.sparks.append(
                Spark(
                    sx + random.uniform(-8.0, 8.0),
                    sy + random.uniform(-6.0, 6.0),
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    random.uniform(0.45, 0.9),
                    0.9,
                    color,
                    random.uniform(1.5, 3.2),
                )
            )

    def update(self, dt: float) -> None:
        self.time += dt
        self.update_clouds(dt)
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
        if self.lighthouse_flash > 0:
            self.lighthouse_flash = max(0.0, self.lighthouse_flash - dt * 1.4)
        if self.sun_flash > 0:
            self.sun_flash = max(0.0, self.sun_flash - dt * 1.4)
        if self.dialogue_timer > 0:
            self.dialogue_timer = max(0.0, self.dialogue_timer - dt)
        self.update_effects(dt)
        if self.mode != "game":
            return
        if self.modal is None:
            self.update_camera(dt)
            self.game.update(dt)
            self.resolve_pending()
        self.autosave_timer += dt
        if self.autosave_timer >= 35.0:
            self.autosave_timer = 0.0
            if self.modal is None:
                try:
                    self.game.save()
                except OSError:
                    pass

    def update_camera(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        speed = 430.0 * dt / self.zoom
        moved = False
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.camera_x -= speed
            moved = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.camera_x += speed
            moved = True
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.camera_y -= speed
            moved = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.camera_y += speed
            moved = True
        if moved:
            self.clamp_camera()

    def update_clouds(self, dt: float) -> None:
        for cloud in self.clouds:
            cloud["x"] += cloud["speed"] * dt
            if cloud["x"] > WIDTH + 180:
                cloud["x"] = -180.0

    def update_effects(self, dt: float) -> None:
        alive: List[Floater] = []
        for floater in self.floaters:
            floater.life -= dt
            floater.y -= 30.0 * dt
            if floater.life > 0:
                alive.append(floater)
        self.floaters = alive
        sparks: List[Spark] = []
        for spark in self.sparks:
            spark.life -= dt
            spark.x += spark.vx * dt
            spark.y += spark.vy * dt
            spark.vy += 150.0 * dt
            if spark.life > 0:
                sparks.append(spark)
        self.sparks = sparks

    def render(self) -> None:
        self.buttons = []
        if self.mode == "title":
            self.render_title()
        else:
            self.render_game()

    def draw_background(self, title: bool = False) -> None:
        hour = 9.0 if title else self.game.hour
        night = hour < 6.0 or hour >= 19.0
        if night:
            top = (24, 35, 64)
            bottom = (43, 76, 106)
        elif hour < 7.5:
            top = (105, 151, 195)
            bottom = (244, 191, 139)
        elif hour >= 17.5:
            top = (118, 168, 206)
            bottom = (244, 170, 127)
        else:
            top = COLORS["sky"]
            bottom = (205, 236, 242)
        for y in range(0, HEIGHT, 6):
            ratio = y / HEIGHT
            color = art.mix_color(top, bottom, ratio)
            pygame.draw.rect(self.screen, color, (0, y, WIDTH, 6))
        self.draw_clouds(title)

    def draw_clouds(self, title: bool = False) -> None:
        for index, cloud in enumerate(self.clouds):
            scale = cloud["scale"] * (1.08 if title else 1.0)
            alpha = cloud["alpha"]
            width = int(120 * scale)
            height = int(38 * scale)
            surface = pygame.Surface((width * 2, height * 2), pygame.SRCALPHA)
            color = (255, 255, 255, alpha)
            pygame.draw.ellipse(surface, color, (0, height, width, height))
            pygame.draw.ellipse(surface, color, (int(width * 0.36), 0, int(width * 0.82), height))
            pygame.draw.ellipse(surface, color, (int(width * 0.72), int(height * 0.36), int(width * 0.68), int(height * 0.9)))
            self.screen.blit(surface, (int(cloud["x"]), int(cloud["y"])))

    def render_title(self) -> None:
        self.draw_background(True)
        sun_rect = pygame.Rect(1004, 62, 112, 112)
        sun_hovered = sun_rect.collidepoint(self.mouse_pos)
        pulse = self.sun_flash + (0.35 if sun_hovered else 0.0)
        if pulse > 0:
            art.glow(self.screen, 1060, 118, int(74 + 12 * min(1.0, pulse)), COLORS["gold_light"], int(70 * min(1.0, pulse)))
        pygame.draw.circle(self.screen, COLORS["gold_light"], (1060, 118), 56)
        pygame.draw.circle(self.screen, COLORS["gold"], (1060, 118), 44)
        pygame.draw.circle(
            self.screen,
            COLORS["cream"] if sun_hovered else COLORS["gold_light"],
            (1060, 118),
            60,
            3 if sun_hovered else 2,
        )
        self.hitbox(sun_rect, self.trigger_sun_alert)
        self.draw_title_island()
        panel(self.screen, pygame.Rect(58, 58, 448, 602), COLORS["paper"], radius=28, border=2, border_color=COLORS["paper_dark"])
        text(self.screen, "AMARA", (100, 104), 70, COLORS["green_dark"], bold=True, shadow=False)
        text(self.screen, "TOWNSHIP", (104, 172), 34, COLORS["gold_dark"], bold=True)
        pygame.draw.line(self.screen, COLORS["gold"], (104, 240), (282, 240), 4)
        text(self.screen, "Desa kecil, hari yang hangat,", (104, 262), 23, COLORS["ink_soft"])
        text(self.screen, "dan cerita yang tumbuh perlahan.", (104, 294), 23, COLORS["ink_soft"])
        y = 356
        self.ui_button(pygame.Rect(102, y, 354, 58), "Mulai Baru", self.start_new_game, COLORS["green"], icon="seed", size=22)
        has_save = self.game.has_save()
        self.ui_button(
            pygame.Rect(102, y + 74, 354, 58),
            "Lanjutkan",
            self.continue_game,
            COLORS["gold_dark"],
            icon="arrow",
            size=20,
            disabled=not has_save,
        )
        self.ui_button(pygame.Rect(102, y + 148, 354, 58), "Keluar", lambda: setattr(self, "running", False), COLORS["wood_dark"], icon="close", size=20)
        text(self.screen, "WASD geser kamera  •  Scroll zoom", (104, 576), 17, COLORS["ink_soft"])
        text(self.screen, "Klik untuk beraksi", (104, 598), 17, COLORS["ink_soft"])
        text(self.screen, "AMARA Township  •  v1.0", (104, 624), 14, COLORS["shadow_soft"])
        if self.toast_timer > 0:
            self.draw_toast()

    def draw_title_island(self) -> None:
        center_x = 850.0
        center_y = 490.0
        size = 8
        scale = 0.9

        def project(gx: float, gy: float) -> Tuple[int, int]:
            return (
                int(center_x + (gx - gy) * art.TILE_W * 0.5 * scale),
                int(center_y + (gx + gy - size) * art.TILE_H * 0.5 * scale),
            )

        art.draw_island(self.screen, project, size, scale, self.time)
        self.screen.set_clip(pygame.Rect(510, 250, 730, 470))
        art.draw_building(self.screen, "house", project(4, 3)[0], project(4, 3)[1], 0.76, self.time)
        art.draw_building(self.screen, "barn", project(6, 4)[0], project(6, 4)[1], 0.6, self.time)
        art.draw_building(self.screen, "market", project(2, 4)[0], project(2, 4)[1], 0.62, self.time)
        art.draw_building(self.screen, LIGHTHOUSE_KIND, project(7, 6)[0], project(7, 6)[1], 0.55, self.time)
        for gx, gy, variant in ((1, 2, 0), (7, 2, 1), (2, 7, 2), (6, 7, 3), (7, 5, 4)):
            px, py = project(gx, gy)
            art.draw_tree(self.screen, px, py, 0.66, self.time, variant)
        px, py = project(4, 5)
        art.draw_character(self.screen, px, py, 0.9, True, self.time * 6.0, "right", 0)
        px, py = project(5, 5)
        art.draw_cow(self.screen, px, py, 0.65, self.time, False, 0)
        self.screen.set_clip(None)
        pygame.draw.ellipse(self.screen, (57, 127, 151), (510, 674, 730, 42))
        pygame.draw.ellipse(self.screen, (84, 169, 190), (522, 680, 706, 30))

    def render_game(self) -> None:
        self.draw_background(False)
        art.draw_island(self.screen, self.project, self.game.SIZE, self.zoom, self.time)
        self.draw_tiles()
        self.draw_ground_overlay()
        self.draw_objects()
        self.draw_day_night()
        self.draw_effects()
        self.draw_top_bar()
        self.draw_quest_panel()
        self.draw_bottom_bar()
        if self.dialogue and self.dialogue_timer > 0:
            self.draw_dialogue()
        if self.toast_timer > 0:
            self.draw_toast()
        self.draw_tooltip()
        if self.modal is not None:
            self.draw_modal()

    def draw_tiles(self) -> None:
        size = self.game.SIZE
        for depth in range(size * 2 - 1):
            for gx in range(size):
                gy = depth - gx
                if gy < 0 or gy >= size:
                    continue
                sx, sy = self.project(gx, gy)
                if sx < -90 or sx > WIDTH + 90 or sy < -70 or sy > HEIGHT + 80:
                    continue
                kind = self.game.tiles[gy][gx]
                variant = (gx * 7 + gy * 13 + gx * gy) % 11
                art.draw_tile(self.screen, sx, sy, kind, self.zoom, self.time, variant)
                flower = self.game.flowers.get((gx, gy))
                if flower is not None:
                    art.draw_flowers(self.screen, sx, sy - 2 * self.zoom, self.zoom, flower, self.time)

    def draw_ground_overlay(self) -> None:
        if self.hover_tile is None:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        if self.build_kind is not None:
            catalog = BUILD_CATALOG[self.build_kind]
            w = catalog["w"]
            h = catalog["h"]
            gx, gy = self.hover_tile
            start_x = int(gx - w // 2)
            start_y = int(gy - h // 2)
            valid = self.game.can_place(self.build_kind, gx, gy)
            fill = (90, 210, 120, 92) if valid else (220, 84, 74, 88)
            line = COLORS["green_light"] if valid else COLORS["red"]
            for dy in range(h):
                for dx in range(w):
                    sx, sy = self.project(start_x + dx, start_y + dy)
                    points = art.diamond(sx, sy, art.TILE_W * self.zoom * 0.92, art.TILE_H * self.zoom * 0.92)
                    pygame.draw.polygon(overlay, fill, points)
                    pygame.draw.lines(overlay, (line[0], line[1], line[2], 220), True, points, 2)
        else:
            gx, gy = self.hover_tile
            sx, sy = self.project(gx, gy)
            points = art.diamond(sx, sy, art.TILE_W * self.zoom * 0.94, art.TILE_H * self.zoom * 0.94)
            pygame.draw.polygon(overlay, (255, 244, 184, 45), points)
            pygame.draw.lines(overlay, COLORS["gold_light"], True, points, 2)
        self.screen.blit(overlay, (0, 0))

    def draw_objects(self) -> None:
        objects: List[Tuple[float, int, str, Any]] = []
        for gx, gy, variant in self.game.trees:
            objects.append((gx + gy, 3, "tree", (gx, gy, variant)))
        for gx, gy, variant in self.game.rocks:
            objects.append((gx + gy, 2, "rock", (gx, gy, variant)))
        for plot in self.game.plots:
            objects.append((plot.gx + plot.gy, 1, "plot", plot))
        for animal in self.game.animals:
            objects.append((animal.gx + animal.gy, 2, "animal", animal))
        for npc in self.game.npcs:
            objects.append((npc["gx"] + npc["gy"], 2, "npc", npc))
        for building in self.game.buildings:
            objects.append((building.gx + building.gy, 1, "building", building))
        objects.append((self.game.player.x + self.game.player.y, 2, "player", self.game.player))
        objects.sort(key=lambda item: (item[0], item[1]))
        for _, _, kind, item in objects:
            if kind == "tree":
                gx, gy, variant = item
                self.draw_object_at(gx, gy, "", art.draw_tree, 0.0, variant)
            elif kind == "rock":
                gx, gy, variant = item
                sx, sy = self.project(gx, gy)
                if self.on_screen(sx, sy):
                    art.draw_rock(self.screen, sx, sy, self.zoom, variant)
            elif kind == "plot":
                self.draw_plot_object(item)
            elif kind == "animal":
                self.draw_animal_object(item)
            elif kind == "npc":
                self.draw_npc_object(item)
            elif kind == "building":
                self.draw_building_object(item)
            else:
                self.draw_player_object()

    def on_screen(self, sx: float, sy: float, margin: int = 160) -> bool:
        return -margin <= sx <= WIDTH + margin and -margin <= sy <= HEIGHT + margin

    def draw_object_at(self, gx: float, gy: float, icon: str, draw: Callable[..., None], extra: float, variant: int) -> None:
        sx, sy = self.project(gx, gy)
        if not self.on_screen(sx, sy):
            return
        draw(self.screen, sx, sy, self.zoom, self.time, variant)

    def draw_plot_object(self, plot: Plot) -> None:
        sx, sy = self.project(plot.gx, plot.gy)
        if not self.on_screen(sx, sy):
            return
        variant = (plot.gx * 5 + plot.gy * 3) % 7
        art.draw_plot(self.screen, sx, sy, self.zoom, variant)
        if plot.crop is not None:
            art.draw_crop(self.screen, sx, sy, self.zoom, plot.crop, plot.stage, self.time, variant)
            if plot.ready:
                art.draw_bubble(self.screen, sx + 24 * self.zoom, sy - 36 * self.zoom, CROPS[plot.crop]["icon"], self.zoom, COLORS["gold"])

    def draw_animal_object(self, animal: Animal) -> None:
        sx, sy = self.project(animal.gx, animal.gy)
        if not self.on_screen(sx, sy):
            return
        if animal.kind == "cow":
            art.draw_cow(self.screen, sx, sy, self.zoom, self.time, animal.ready, animal.variant)
        else:
            art.draw_chicken(self.screen, sx, sy, self.zoom, self.time, animal.ready, animal.variant)

    def draw_npc_object(self, npc: Dict[str, Any]) -> None:
        sx, sy = self.project(float(npc["gx"]), float(npc["gy"]))
        if not self.on_screen(sx, sy):
            return
        art.draw_npc(self.screen, sx, sy, self.zoom, self.time, int(npc.get("variant", 0)))
        name = str(npc.get("name", "Warga"))
        width = text_width(name, 15, True) + 18
        bubble = pygame.Rect(int(sx - width / 2), int(sy - 92 * self.zoom), width, 26)
        pygame.draw.rect(self.screen, COLORS["paper"], bubble, border_radius=9)
        pygame.draw.rect(self.screen, COLORS["paper_dark"], bubble, width=1, border_radius=9)
        text(self.screen, name, bubble.center, 15, COLORS["ink"], bold=True, anchor="center")

    def draw_building_object(self, building: Building) -> None:
        sx, sy = self.project(building.gx, building.gy)
        if not self.on_screen(sx, sy):
            return
        art.draw_building(self.screen, building.kind, sx, sy, self.zoom, self.time, building.ready)
        if building.kind == LIGHTHOUSE_KIND and self.lighthouse_flash > 0:
            art.draw_lighthouse_beam(
                self.screen,
                sx,
                sy - 111 * self.zoom,
                self.zoom,
                self.time,
                self.lighthouse_flash,
            )

    def draw_player_object(self) -> None:
        player = self.game.player
        sx, sy = self.project(player.x, player.y)
        carrying = self.selected_seed if player.path else None
        art.draw_character(self.screen, sx, sy, self.zoom, player.moving, player.phase, player.facing, 0, carrying)

    def draw_day_night(self) -> None:
        hour = self.game.hour
        alpha = 0.0
        if hour < 5.0:
            alpha = 138.0
        elif hour < 7.0:
            alpha = 138.0 * (7.0 - hour) / 2.0
        elif hour >= 19.0:
            if hour < 20.5:
                alpha = 126.0 * (hour - 19.0) / 1.5
            else:
                alpha = 126.0
        if alpha <= 0:
            return
        tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        tint.fill((20, 32, 70, int(alpha)))
        self.screen.blit(tint, (0, 0))

    def draw_effects(self) -> None:
        for spark in self.sparks:
            ratio = max(0.0, spark.life / spark.max_life)
            art.draw_sparkle(self.screen, spark.x, spark.y, spark.radius * ratio, spark.color, int(220 * ratio))
        for floater in self.floaters:
            ratio = max(0.0, min(1.0, floater.life / 0.45))
            font = get_font(20, True)
            image = font.render(floater.value, True, floater.color)
            shadow = font.render(floater.value, True, COLORS["shadow"])
            image.set_alpha(int(255 * ratio))
            shadow.set_alpha(int(170 * ratio))
            self.screen.blit(shadow, (int(floater.x - image.get_width() / 2) + 2, int(floater.y) + 2))
            self.screen.blit(image, (int(floater.x - image.get_width() / 2), int(floater.y)))

    def draw_top_bar(self) -> None:
        bar = pygame.Rect(16, 12, WIDTH - 32, 64)
        panel(self.screen, bar, COLORS["paper"], radius=20, border=1, border_color=COLORS["paper_dark"])
        pygame.draw.circle(self.screen, COLORS["green_dark"], (50, 44), 21)
        pygame.draw.circle(self.screen, COLORS["green"], (50, 42), 21)
        draw_icon(self.screen, "seed", (50, 43), 22, COLORS["cream"])
        text(self.screen, "AMARA", (80, 20), 25, COLORS["green_dark"], bold=True)
        text(self.screen, "TOWNSHIP", (80, 48), 14, COLORS["gold_dark"], bold=True)
        pygame.draw.line(self.screen, COLORS["paper_dark"], (204, 24), (204, 64), 2)
        draw_icon(self.screen, "coin", (232, 44), 24, COLORS["gold_dark"])
        text(self.screen, str(self.game.coins), (250, 44), 21, COLORS["ink"], bold=True, anchor="midleft")
        draw_icon(self.screen, "gem", (342, 44), 22, COLORS["teal_dark"])
        text(self.screen, str(self.game.gems), (360, 44), 21, COLORS["ink"], bold=True, anchor="midleft")
        draw_icon(self.screen, "xp", (434, 44), 22, COLORS["gold"])
        text(self.screen, "Lv {}".format(self.game.level), (452, 44), 19, COLORS["ink"], bold=True, anchor="midleft")
        draw_progress(self.screen, pygame.Rect(520, 44, 116, 14), self.game.xp / max(1, self.game.xp_to_next))
        text(self.screen, "{}/{} XP".format(self.game.xp, self.game.xp_to_next), (520, 22), 15, COLORS["ink_soft"], bold=True)
        icon = "moon" if self.game.is_night() else "sun"
        draw_icon(self.screen, icon, (678, 44), 24, COLORS["gold"])
        text(self.screen, "Hari {}".format(self.game.day), (696, 22), 15, COLORS["ink_soft"], bold=True)
        text(self.screen, self.game.time_label(), (696, 42), 21, COLORS["ink"], bold=True)
        self.ui_button(pygame.Rect(884, 25, 44, 38), "", lambda: setattr(self, "modal", "help"), COLORS["teal_dark"], icon="help", size=18)
        self.ui_button(pygame.Rect(938, 25, 124, 38), "JURNAL", self.open_journal, COLORS["gold_dark"], icon="lock", size=17)
        self.ui_button(pygame.Rect(1072, 25, 94, 38), "SIMPAN", lambda: self.save_game(True), COLORS["green"], icon="check", size=16)
        self.ui_button(pygame.Rect(1176, 25, 80, 38), "MENU", self.return_to_title, COLORS["wood_dark"], icon="arrow", size=16)

    def draw_quest_panel(self) -> None:
        rect = pygame.Rect(WIDTH - 356, 92, 340, 196)
        panel(self.screen, rect, COLORS["paper"], radius=18, border=1, border_color=COLORS["paper_dark"])
        pygame.draw.rect(self.screen, COLORS["gold"], (rect.x, rect.y, 6, rect.h), border_top_left_radius=10, border_bottom_left_radius=10)
        draw_icon(self.screen, "clipboard", (rect.x + 28, rect.y + 28), 22, COLORS["wood_dark"])
        text(self.screen, "MISI", (rect.x + 48, rect.y + 16), 17, COLORS["gold_dark"], bold=True)
        quest = self.game.current_quest
        if quest is None:
            text(self.screen, "Semua misi selesai.", (rect.x + 18, rect.y + 56), 22, COLORS["green_dark"], bold=True)
            text(self.screen, "Desamu tumbuh dengan baik.", (rect.x + 18, rect.y + 90), 18, COLORS["ink_soft"])
            return
        text(self.screen, quest.title, (rect.x + 18, rect.y + 42), 22, COLORS["ink"], bold=True)
        lines = wrap_text(quest.description, 17, rect.w - 36)
        y = rect.y + 74
        for line in lines[:2]:
            text(self.screen, line, (rect.x + 18, y), 17, COLORS["ink_soft"])
            y += 22
        draw_progress(self.screen, pygame.Rect(rect.x + 18, rect.y + 130, rect.w - 150, 14), quest.progress / max(1, quest.target), COLORS["gold"])
        text(self.screen, "{}/{}".format(min(quest.progress, quest.target), quest.target), (rect.x + 18, rect.y + 154), 16, COLORS["ink_soft"], bold=True)
        if quest.complete:
            self.ui_button(pygame.Rect(rect.right - 118, rect.y + 126, 102, 40), "KLAIM", self.claim_quest, COLORS["gold_dark"], icon="check", size=16)
        else:
            text(self.screen, "+{} koin  +{} XP".format(quest.coins, quest.xp), (rect.right - 16, rect.y + 154), 15, COLORS["gold_dark"], bold=True, anchor="topright")

    def claim_quest(self) -> None:
        success, message = self.game.claim_quest()
        if success:
            self.spawn_burst(WIDTH - 170, 230, COLORS["gold_light"], 16)
            self.toast(message)

    def draw_bottom_bar(self) -> None:
        bar = pygame.Rect(16, HEIGHT - 92, WIDTH - 32, 80)
        panel(self.screen, bar, COLORS["paper"], radius=20, border=1, border_color=COLORS["paper_dark"])
        text(self.screen, "BENIH", (30, bar.y + 24), 15, COLORS["ink_soft"], bold=True)
        x = 92
        for index, (crop, data) in enumerate(CROPS.items()):
            selected = crop == self.selected_seed
            color = COLORS["gold_dark"] if selected else COLORS["green_dark"]
            self.ui_button(
                pygame.Rect(x, bar.y + 10, 120, 44),
                data["label"],
                lambda name=crop: self.select_seed(name),
                color,
                icon=data["icon"],
                size=18,
            )
            text(self.screen, "{} koin".format(data["cost"]), (x + 60, bar.y + 58), 14, COLORS["ink_soft"], bold=True, anchor="midtop")
            x += 126
        draw_icon(self.screen, "seed", (474, bar.y + 29), 24, COLORS["green_dark"])
        text(self.screen, "Klik kebun untuk menanam", (492, bar.y + 18), 17, COLORS["ink_soft"])
        draw_icon(self.screen, "wheat", (474, bar.y + 55), 24, COLORS["gold_dark"])
        text(self.screen, "Klik tanaman siap untuk panen", (492, bar.y + 44), 17, COLORS["ink_soft"])
        self.ui_button(pygame.Rect(850, bar.y + 14, 120, 52), "Bangun", lambda: setattr(self, "modal", "build"), COLORS["orange"], icon="hammer", size=18)
        self.ui_button(pygame.Rect(980, bar.y + 14, 120, 52), "Pasar", lambda: setattr(self, "modal", "market"), COLORS["teal_dark"], icon="shop", size=18)
        self.ui_button(pygame.Rect(1110, bar.y + 14, 130, 52), "Produksi", lambda: setattr(self, "modal", "production"), COLORS["wood_dark"], icon="gear", size=18)

    def draw_dialogue(self) -> None:
        width = min(760, text_width(self.dialogue, 19) + 72)
        lines = wrap_text(self.dialogue, 19, width - 68)
        height = 36 + len(lines) * 24
        rect = pygame.Rect(WIDTH // 2 - width // 2, HEIGHT - 110 - height, width, height)
        panel(self.screen, rect, COLORS["cream"], radius=18, border=2, border_color=COLORS["wood"])
        draw_icon(self.screen, "clipboard", (rect.x + 28, rect.centery), 24, COLORS["wood_dark"])
        for index, line in enumerate(lines):
            text(self.screen, line, (rect.x + 50, rect.y + 18 + index * 24), 19, COLORS["ink"])

    def draw_toast(self) -> None:
        alpha = min(1.0, self.toast_timer / 0.4)
        size = fit_size(self.toast_text, 19, WIDTH - 100, True)
        width = text_width(self.toast_text, size, True) + 58
        rect = pygame.Rect(WIDTH // 2 - width // 2, 88, width, 46)
        surface = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(surface, (52, 38, 28, int(225 * alpha)), surface.get_rect(), border_radius=16)
        pygame.draw.rect(surface, (255, 244, 194, int(120 * alpha)), surface.get_rect(), width=1, border_radius=16)
        self.screen.blit(surface, rect.topleft)
        text(self.screen, self.toast_text, rect.center, size, COLORS["cream"], bold=True, anchor="center")

    def draw_tooltip(self) -> None:
        if self.hover_tile is None or self.modal is not None:
            return
        gx, gy = self.hover_tile
        if self.build_kind is not None:
            catalog = BUILD_CATALOG[self.build_kind]
            value = "{}  •  {} koin".format(catalog["label"], catalog["cost"])
        else:
            obj = self.game.object_at(gx, gy)
            if obj is None:
                return
            kind, target = obj
            value = self.game.object_label(kind, target)
        width = text_width(value, 16, True) + 24
        x = min(self.mouse_pos[0] + 18, WIDTH - width - 12)
        y = max(100, self.mouse_pos[1] - 32)
        rect = pygame.Rect(int(x), int(y), int(width), 34)
        panel(self.screen, rect, COLORS["ink"], radius=10, shadow=False)
        text(self.screen, value, rect.center, 16, COLORS["cream"], bold=True, anchor="center")

    def ui_button(
        self,
        rect: pygame.Rect,
        label: str,
        action: Callable[[], None],
        color: Tuple[int, int, int],
        icon: Optional[str] = None,
        size: int = 16,
        disabled: bool = False,
    ) -> None:
        hovered = rect.collidepoint(self.mouse_pos) and not disabled
        pressed = hovered and pygame.mouse.get_pressed()[0]
        button(
            self.screen,
            rect,
            label,
            hovered=hovered,
            pressed=pressed,
            color=color,
            icon=icon,
            size=size,
            disabled=disabled,
        )
        self.buttons.append(UIButton(rect, label, action, color, icon, disabled))

    def hitbox(self, rect: pygame.Rect, action: Callable[[], None], disabled: bool = False) -> None:
        self.buttons.append(UIButton(rect, "", action, COLORS["paper"], None, disabled))

    def draw_modal(self) -> None:
        self.buttons = []
        if self.modal == "journal_pin":
            self.journal_lock.render()
        elif self.modal == "safe_room":
            self.safe_room.render()
        elif self.modal == "decoy":
            self.safe_room.render_decoy()
        elif self.modal == "help":
            self.draw_help_modal()
        elif self.modal == "build":
            self.draw_build_modal()
        elif self.modal == "market":
            self.draw_market_modal()
        elif self.modal == "production":
            self.draw_production_modal()

    def draw_modal_backdrop(self) -> None:
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((18, 14, 10, 152))
        self.screen.blit(shade, (0, 0))

    def draw_modal_frame(self, rect: pygame.Rect, title: str, icon: str) -> None:
        self.draw_modal_backdrop()
        panel(self.screen, rect, COLORS["paper"], radius=22, border=2, border_color=COLORS["paper_dark"])
        pygame.draw.rect(
            self.screen,
            COLORS["green_dark"],
            pygame.Rect(rect.x, rect.y, rect.w, 62),
            border_top_left_radius=22,
            border_top_right_radius=22,
        )
        draw_icon(self.screen, icon, (rect.x + 34, rect.y + 31), 24, COLORS["gold_light"])
        text(self.screen, title, (rect.x + 56, rect.y + 31), 26, COLORS["cream"], bold=True, anchor="midleft")
        self.ui_button(pygame.Rect(rect.right - 54, rect.y + 14, 36, 34), "", self.close_modal, COLORS["red_dark"], icon="close", size=14)

    def close_modal(self) -> None:
        self.modal = None

    def draw_help_modal(self) -> None:
        rect = pygame.Rect(WIDTH // 2 - 330, 100, 660, 520)
        self.draw_modal_frame(rect, "CARA BERMAIN", "clipboard")
        lines = [
            ("WASD / panah", "Geser kamera. Seret klik kanan juga bisa."),
            ("Scroll", "Zoom masuk dan keluar."),
            ("Klik kebun kosong", "Tanam benih yang dipilih."),
            ("Klik kebun siap", "Panen hasil dan dapatkan XP."),
            ("Klik hewan", "Beri makan atau ambil hasil."),
            ("Pasar", "Kirim pesanan dan jual hasil panen."),
            ("Kincir", "Produksi roti, keju, dan kue."),
            ("B", "Buka katalog bangunan."),
            ("M / P", "Buka pasar atau produksi."),
            ("F", "Fokuskan kamera ke player."),
        ]
        y = rect.y + 80
        for index, (key, desc) in enumerate(lines):
            color = COLORS["cream"] if index % 2 == 0 else COLORS["paper_dark"]
            pygame.draw.rect(self.screen, color, (rect.x + 22, y - 5, rect.w - 44, 30), border_radius=8)
            text(self.screen, key, (rect.x + 34, y + 10), 17, COLORS["green_dark"], bold=True, anchor="midleft")
            text(self.screen, desc, (rect.x + 220, y + 10), 17, COLORS["ink_soft"], anchor="midleft")
            y += 36
        self.ui_button(pygame.Rect(rect.centerx - 90, rect.bottom - 58, 180, 44), "Mengerti", self.close_modal, COLORS["green"], size=19)

    def draw_build_modal(self) -> None:
        rect = pygame.Rect(WIDTH // 2 - 430, 70, 860, 580)
        self.draw_modal_frame(rect, "BANGUN DESA", "hammer")
        text(self.screen, "Pilih bangunan, lalu klik tanah kosong di peta.", (rect.x + 24, rect.y + 74), 18, COLORS["ink_soft"])
        x0 = rect.x + 24
        y0 = rect.y + 110
        for index, (kind, data) in enumerate(BUILD_CATALOG.items()):
            col = index % 2
            row = index // 2
            card = pygame.Rect(x0 + col * 412, y0 + row * 152, 400, 140)
            panel(self.screen, card, COLORS["cream"], radius=14, border=1, border_color=COLORS["paper_dark"])
            draw_icon(self.screen, data["icon"], (card.x + 30, card.y + 30), 30, COLORS["wood_dark"])
            text(self.screen, data["label"], (card.x + 56, card.y + 12), 21, COLORS["ink"], bold=True)
            lines = wrap_text(data["description"], 17, card.w - 72)
            for line_index, line in enumerate(lines[:2]):
                text(self.screen, line, (card.x + 56, card.y + 42 + line_index * 22), 17, COLORS["ink_soft"])
            text(self.screen, "{} koin".format(data["cost"]), (card.x + 18, card.y + 104), 18, COLORS["gold_dark"], bold=True)
            disabled = self.game.coins < data["cost"]
            self.ui_button(
                pygame.Rect(card.right - 108, card.bottom - 46, 92, 36),
                "PILIH",
                lambda name=kind: self.choose_build(name),
                COLORS["green"],
                size=17,
                disabled=disabled,
            )

    def choose_build(self, kind: str) -> None:
        self.modal = None
        self.build_kind = kind
        self.toast("Klik tanah kosong untuk membangun {}.".format(BUILD_CATALOG[kind]["label"]))

    def draw_market_modal(self) -> None:
        rect = pygame.Rect(WIDTH // 2 - 430, 68, 860, 612)
        self.draw_modal_frame(rect, "PASAR DESA", "shop")
        text(self.screen, "PESANAN WARGA", (rect.x + 24, rect.y + 74), 18, COLORS["gold_dark"], bold=True)
        for index, order in enumerate(self.game.orders[:3]):
            self.draw_order_card(rect, order, rect.x + 24, rect.y + 102 + index * 94, rect.w - 48)
        text(self.screen, "JUAL CEPAT", (rect.x + 24, rect.y + 390), 18, COLORS["gold_dark"], bold=True)
        items = [item for item in ITEM_LABELS if self.game.inventory.get(item, 0) > 0]
        if not items:
            panel(self.screen, pygame.Rect(rect.x + 24, rect.y + 420, rect.w - 48, 48), COLORS["cream"], radius=10, shadow=False)
            text(self.screen, "Belum ada hasil panen untuk dijual.", (rect.x + 44, rect.y + 444), 18, COLORS["ink_soft"], anchor="midleft")
        for index, item in enumerate(items[:8]):
            col = index % 4
            row = index // 4
            card = pygame.Rect(rect.x + 24 + col * 205, rect.y + 420 + row * 84, 197, 76)
            panel(self.screen, card, COLORS["cream"], radius=10, shadow=False)
            draw_icon(self.screen, ITEM_ICONS[item], (card.x + 22, card.y + 20), 22, COLORS["orange"])
            text(self.screen, ITEM_LABELS[item], (card.x + 42, card.y + 8), 17, COLORS["ink"], bold=True)
            text(self.screen, "x{}  •  {} koin".format(self.game.inventory[item], SELL_PRICES[item]), (card.x + 12, card.y + 48), 15, COLORS["ink_soft"])
            self.ui_button(
                pygame.Rect(card.right - 68, card.y + 40, 60, 30),
                "JUAL",
                lambda name=item: self.sell_item(name),
                COLORS["teal_dark"],
                size=14,
            )

    def draw_order_card(self, parent: pygame.Rect, order: Order, x: int, y: int, width: int) -> None:
        card = pygame.Rect(x, y, width, 84)
        panel(self.screen, card, COLORS["cream"], radius=12, shadow=False)
        entries = list(order.items.items())
        cursor = card.x + 16
        for index, (item, amount) in enumerate(entries):
            draw_icon(self.screen, ITEM_ICONS[item], (cursor + 12, card.y + 24), 22, COLORS["orange"])
            text(self.screen, "{} x{}".format(ITEM_LABELS[item], amount), (cursor + 28, card.y + 14), 17, COLORS["ink"], bold=True)
            cursor += 180
        ready = all(self.game.inventory.get(item, 0) >= amount for item, amount in entries)
        status_color = COLORS["green_dark"] if ready else COLORS["red_dark"]
        status = "Siap dikirim" if ready else "Barang belum lengkap"
        text(self.screen, status, (card.x + 16, card.y + 50), 15, status_color, bold=True)
        draw_icon(self.screen, "coin", (card.right - 208, card.y + 22), 20, COLORS["gold_dark"])
        text(self.screen, str(order.coins), (card.right - 194, card.y + 22), 18, COLORS["ink"], bold=True, anchor="midleft")
        text(self.screen, "+{} XP".format(order.xp), (card.right - 128, card.y + 22), 15, COLORS["teal_dark"], bold=True, anchor="midleft")
        self.ui_button(
            pygame.Rect(card.right - 102, card.y + 43, 88, 34),
            "KIRIM",
            lambda oid=order.order_id: self.deliver_order(oid),
            COLORS["green"],
            size=15,
            disabled=not ready,
        )

    def deliver_order(self, order_id: int) -> None:
        success, message = self.game.deliver_order(order_id)
        if success:
            self.spawn_burst(WIDTH // 2, 170, COLORS["gold_light"], 16)
        self.toast(message)

    def sell_item(self, item: str) -> None:
        success, message = self.game.sell_item(item)
        if success:
            self.spawn_burst(WIDTH // 2, 170, COLORS["gold"], 8)
        self.toast(message)

    def draw_production_modal(self) -> None:
        rect = pygame.Rect(WIDTH // 2 - 330, 88, 660, 536)
        self.draw_modal_frame(rect, "KINCIR PRODUKSI", "gear")
        windmill = next((building for building in self.game.buildings if building.kind == "windmill"), None)
        if windmill is None:
            text(self.screen, "Kincir belum dibangun.", rect.center, 21, COLORS["ink_soft"], anchor="center")
            return
        if windmill.recipe is not None:
            data = RECIPES[windmill.recipe]
            panel(self.screen, pygame.Rect(rect.x + 24, rect.y + 78, rect.w - 48, 70), COLORS["cream"], radius=12, shadow=False)
            draw_icon(self.screen, data["icon"], (rect.x + 50, rect.y + 113), 28, COLORS["orange"])
            text(self.screen, "Membuat {}".format(data["label"]), (rect.x + 76, rect.y + 86), 20, COLORS["ink"], bold=True)
            draw_progress(self.screen, pygame.Rect(rect.x + 76, rect.y + 116, 330, 12), windmill.progress, COLORS["gold"])
            if windmill.ready:
                self.ui_button(pygame.Rect(rect.right - 132, rect.y + 94, 100, 38), "AMBIL", lambda: self.collect_production(windmill), COLORS["gold_dark"], icon="check", size=17)
            else:
                text(self.screen, "{}%".format(int(windmill.progress * 100)), (rect.right - 84, rect.y + 113), 19, COLORS["gold_dark"], bold=True, anchor="center")
        else:
            text(self.screen, "Pilih resep untuk mulai memproduksi.", (rect.x + 24, rect.y + 82), 18, COLORS["ink_soft"])
        y = rect.y + 168
        for recipe, data in RECIPES.items():
            card = pygame.Rect(rect.x + 24, y, rect.w - 48, 88)
            panel(self.screen, card, COLORS["cream"], radius=12, shadow=False)
            draw_icon(self.screen, data["icon"], (card.x + 30, card.y + 30), 30, COLORS["orange"])
            text(self.screen, data["label"], (card.x + 58, card.y + 8), 21, COLORS["ink"], bold=True)
            ingredients = ", ".join("{} x{}".format(ITEM_LABELS[item], amount) for item, amount in data["ingredients"].items())
            text(self.screen, ingredients, (card.x + 58, card.y + 36), 17, COLORS["ink_soft"])
            text(self.screen, "{} detik  •  +{} XP".format(int(data["duration"]), data["xp"]), (card.x + 58, card.y + 62), 15, COLORS["teal_dark"])
            can_make = all(self.game.inventory.get(item, 0) >= amount for item, amount in data["ingredients"].items())
            disabled = windmill.recipe is not None or not can_make
            self.ui_button(
                pygame.Rect(card.right - 110, card.y + 24, 94, 40),
                "BUAT",
                lambda name=recipe: self.start_production(name),
                COLORS["green"],
                size=17,
                disabled=disabled,
            )
            y += 96
        self.ui_button(pygame.Rect(rect.centerx - 70, rect.bottom - 54, 140, 38), "Tutup", self.close_modal, COLORS["wood_dark"], size=18)

    def start_production(self, recipe: str) -> None:
        windmill = next((building for building in self.game.buildings if building.kind == "windmill"), None)
        if windmill is None:
            self.toast("Kincir belum dibangun.")
            return
        success, message = self.game.start_production(windmill, recipe)
        if success:
            self.spawn_burst(WIDTH // 2, 170, COLORS["gold_light"], 10)
        self.toast(message)

    def collect_production(self, windmill: Building) -> None:
        success, message = self.game.collect_production(windmill)
        if success:
            sx, sy = self.project(windmill.gx, windmill.gy)
            self.spawn_float(message, sx, sy - 80)
            self.spawn_burst(sx, sy - 70, COLORS["gold_light"], 14)
        self.toast(message)


def main() -> None:
    app = App()
    app.run()


if __name__ == "__main__":
    main()
