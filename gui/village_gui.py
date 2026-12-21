import math
import tkinter as tk
from tkinter import messagebox

from content.game_content import DIALOGUES, QUEST_REQUIREMENTS, QUEST_REWARD_COINS, QUEST_REWARD_XP, QUEST_TITLE
from exceptions.amara_exceptions import AmaraBaseError
from gui.dialogue import DialogueBox
from gui.safe_room import DecoyScreen, JournalLockDialog, SafeRoomScreen
from gui.theme import COLORS, ThemedButton, center_window, font
from gui.world import VIEW_H, VIEW_W, World
from services.game_service import DisguisedGameService
from services.security_manager import AmaraSessionController


class AmaraVillageApp(tk.Tk):
    def __init__(self, controller: AmaraSessionController):
        super().__init__()
        self.controller = controller
        self.game = DisguisedGameService(controller)
        self.title("Sunnyvale Chronicles - Village Life & Farm")
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        window_x = max(0, (screen_w - 1100) // 2)
        window_y = max(0, (screen_h - 720) // 2)
        self.geometry("1100x720+{}+{}".format(window_x, window_y))
        self.resizable(False, False)
        self.configure(bg=COLORS["cream"])

        self.current_screen = "LOADING"
        self.closing = False
        self.game_started = False
        self.paused = False
        self.frame_count = 0
        self.keys_pressed = set()
        self.worlds = {"village": World("village"), "home": World("home")}
        self.world = self.worlds["village"]
        self.player = {
            "x": 900.0,
            "y": 720.0,
            "tx": None,
            "ty": None,
            "speed": 4.6,
            "step": 0.0,
            "moving": False,
            "stuck": 0,
        }
        self.nearby = None
        self.cam = (0.0, 0.0)
        self.game_frame = None
        self.safe_frame = None
        self.decoy_frame = None
        self.canvas = None
        self.canvas_area = None
        self.dialogue = None
        self.action_button = None
        self.notice_label = None
        self.notice_after = None
        self.notice_token = 0
        self.loading_after = None
        self._loop_after = None
        self.pause_window = None
        self.pause_status = None
        self._action_text = ""
        self.loading_canvas = None

        self.screen_container = tk.Frame(self, bg=COLORS["cream"])
        self.screen_container.pack(fill="both", expand=True)

        self.bind("<KeyPress>", self._on_key_down)
        self.bind("<KeyRelease>", self._on_key_up)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.show_loading_screen()

    def on_close(self):
        if self.closing:
            return
        self.closing = True
        if self.game_started:
            try:
                self.game.save()
            except AmaraBaseError:
                pass
        if self.safe_frame is not None:
            self.safe_frame.cleanup()
        if self._loop_after is not None:
            try:
                self.after_cancel(self._loop_after)
            except Exception:
                pass
            self._loop_after = None
        if self.loading_after is not None:
            try:
                self.after_cancel(self.loading_after)
            except Exception:
                pass
            self.loading_after = None
        self.controller.lock()
        self.destroy()

    def _clear_screen(self):
        if self.safe_frame is not None:
            self.safe_frame.cleanup()
            self.safe_frame = None
        self.decoy_frame = None
        self.game_frame = None
        self.canvas = None
        self.canvas_area = None
        self.dialogue = None
        self.action_button = None
        self.notice_label = None
        self.notice_token += 1
        if self.notice_after is not None:
            try:
                self.after_cancel(self.notice_after)
            except Exception:
                pass
            self.notice_after = None
        if self.loading_after is not None:
            try:
                self.after_cancel(self.loading_after)
            except Exception:
                pass
            self.loading_after = None
        self.paused = False
        if self.pause_window is not None:
            try:
                self.pause_window.destroy()
            except Exception:
                pass
            self.pause_window = None
        self.keys_pressed.clear()
        self.loading_canvas = None
        for child in list(self.screen_container.winfo_children()):
            child.destroy()

    def show_loading_screen(self):
        self.current_screen = "LOADING"
        self._clear_screen()
        self.loading_progress = 0
        canvas = tk.Canvas(self.screen_container, width=1100, height=720, bg=COLORS["sky"], highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        self.loading_canvas = canvas
        canvas.create_rectangle(0, 0, 1100, 470, fill="#8CCFE6", outline="")
        canvas.create_oval(830, 55, 990, 215, fill="#F6D98A", outline="#E7B84B", width=6)
        for cloud_x, cloud_y, scale in [(160, 100, 1.0), (420, 70, 0.8), (690, 130, 0.9)]:
            canvas.create_oval(cloud_x - 55 * scale, cloud_y - 22 * scale, cloud_x + 55 * scale, cloud_y + 22 * scale, fill="#FFFFFF", outline="")
            canvas.create_oval(cloud_x - 30 * scale, cloud_y - 38 * scale, cloud_x + 30 * scale, cloud_y + 12 * scale, fill="#FFFFFF", outline="")
        canvas.create_oval(-240, 340, 640, 900, fill="#8BC34A", outline="")
        canvas.create_oval(360, 310, 1320, 900, fill="#6FBF52", outline="")
        canvas.create_rectangle(0, 520, 1100, 720, fill="#4E9F3D", outline="")
        for house_x, house_y, roof in [(190, 545, COLORS["roof_red"]), (820, 525, COLORS["roof_blue"]), (980, 575, COLORS["roof_orange"])]:
            canvas.create_rectangle(house_x - 60, house_y, house_x + 60, house_y + 90, fill=COLORS["cream"], outline=COLORS["brown"], width=3)
            canvas.create_polygon(house_x - 75, house_y + 8, house_x, house_y - 55, house_x + 75, house_y + 8, fill=roof, outline=COLORS["brown"], width=3)
            canvas.create_rectangle(house_x - 14, house_y + 46, house_x + 14, house_y + 90, fill=COLORS["brown_light"], outline=COLORS["brown"])
        canvas.create_rectangle(300, 125, 800, 305, fill=COLORS["brown"], outline=COLORS["gold"], width=5)
        canvas.create_rectangle(314, 139, 786, 291, fill=COLORS["brown_light"], outline=COLORS["gold_light"], width=2)
        canvas.create_text(550, 190, text="SUNNYVALE", font=font(38, True), fill=COLORS["gold_light"])
        canvas.create_text(550, 238, text="CHRONICLES", font=font(30, True), fill=COLORS["cream"])
        canvas.create_text(550, 273, text="Village Life & Farm", font=font(13, True), fill=COLORS["gold_light"])
        canvas.create_rectangle(350, 612, 750, 634, fill=COLORS["cream_dark"], outline=COLORS["brown"], width=2)
        self.loading_bar = canvas.create_rectangle(354, 616, 354, 630, fill=COLORS["green"], outline="")
        self.loading_text = canvas.create_text(550, 660, text="Memuat desa... 0%", font=font(11, True), fill=COLORS["cream"])
        canvas.create_text(550, 690, text="Prototipe akademik v0.1", font=font(9), fill=COLORS["cream"])
        self.loading_after = self.after(40, self._loading_tick)

    def _loading_tick(self):
        self.loading_after = None
        if self.closing or self.current_screen != "LOADING":
            return
        self.loading_progress = min(100, self.loading_progress + 5)
        width = 392 * self.loading_progress / 100.0
        if self.loading_canvas is not None and self.loading_canvas.winfo_exists():
            self.loading_canvas.coords(self.loading_bar, 354, 616, 354 + width, 630)
            self.loading_canvas.itemconfigure(self.loading_text, text="Memuat desa... {}%".format(self.loading_progress))
        if self.loading_progress >= 100:
            self.loading_after = self.after(300, self.show_title_screen)
        else:
            self.loading_after = self.after(40, self._loading_tick)

    def show_title_screen(self):
        self.current_screen = "TITLE"
        self.controller.lock()
        self._clear_screen()
        canvas = tk.Canvas(self.screen_container, width=1100, height=720, bg=COLORS["sky"], highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        self.title_canvas = canvas

        canvas.create_rectangle(0, 0, 1100, 430, fill="#8CCFE6", outline="")
        canvas.create_oval(900, 40, 1030, 170, fill="#F6D98A", outline="#E7B84B", width=5)
        for cloud_x, cloud_y, scale in [(150, 110, 1.0), (430, 80, 0.75), (730, 120, 0.9)]:
            canvas.create_oval(cloud_x - 55 * scale, cloud_y - 22 * scale, cloud_x + 55 * scale, cloud_y + 22 * scale, fill="#FFFFFF", outline="")
            canvas.create_oval(cloud_x - 30 * scale, cloud_y - 38 * scale, cloud_x + 30 * scale, cloud_y + 12 * scale, fill="#FFFFFF", outline="")
        canvas.create_oval(-260, 340, 620, 900, fill="#8BC34A", outline="")
        canvas.create_oval(360, 320, 1360, 900, fill="#6FBF52", outline="")
        canvas.create_rectangle(0, 560, 1100, 720, fill="#4E9F3D", outline="")
        canvas.create_rectangle(500, 590, 600, 720, fill="#D9BE8C", outline="#C7A876", width=2)

        for house_x, house_y, roof in [(190, 560, COLORS["roof_red"]), (820, 540, COLORS["roof_orange"])]:
            canvas.create_rectangle(house_x - 60, house_y, house_x + 60, house_y + 90, fill=COLORS["cream"], outline=COLORS["brown"], width=3)
            canvas.create_polygon(house_x - 75, house_y + 8, house_x, house_y - 55, house_x + 75, house_y + 8, fill=roof, outline=COLORS["brown"], width=3)
            canvas.create_rectangle(house_x - 14, house_y + 46, house_x + 14, house_y + 90, fill=COLORS["brown_light"], outline=COLORS["brown"])

        canvas.create_rectangle(940, 360, 1000, 560, fill="#FDF3E1", outline=COLORS["brown"], width=3)
        canvas.create_rectangle(930, 345, 1010, 375, fill=COLORS["roof_red"], outline=COLORS["brown"], width=2)
        canvas.create_rectangle(958, 392, 982, 420, fill="#F6D98A", outline=COLORS["brown_light"], width=2)
        canvas.create_polygon(1000, 370, 1090, 340, 1090, 360, 1000, 390, fill="#F6D98A", outline="")

        for tree_x, tree_y, scale in [(110, 610, 1.1), (300, 575, 0.9), (1060, 640, 1.0), (60, 520, 0.8), (860, 650, 0.9)]:
            canvas.create_rectangle(tree_x - 6 * scale, tree_y - 20 * scale, tree_x + 6 * scale, tree_y + 12 * scale, fill="#7A4A2B", outline="#5C3614")
            canvas.create_oval(tree_x - 32 * scale, tree_y - 58 * scale, tree_x + 32 * scale, tree_y + 6 * scale, fill="#4E9F3D", outline="#2F6B2A", width=2)

        canvas.create_rectangle(300, 130, 800, 320, fill=COLORS["brown"], outline=COLORS["gold"], width=5)
        canvas.create_rectangle(314, 144, 786, 306, fill=COLORS["brown_light"], outline=COLORS["gold_light"], width=2)
        canvas.create_text(550, 196, text="SUNNYVALE", font=font(40, True), fill=COLORS["gold_light"])
        canvas.create_text(550, 246, text="CHRONICLES", font=font(32, True), fill=COLORS["cream"])
        canvas.create_text(550, 282, text="Village Life & Farm", font=font(14, True), fill=COLORS["gold_light"])
        canvas.create_text(550, 700, text="Prototipe akademik v0.1 - tidak ada data yang dikirim ke server", font=font(9), fill=COLORS["cream"])

        menu = tk.Frame(self.screen_container, bg=COLORS["paper"], highlightbackground=COLORS["brown_light"], highlightthickness=3)
        menu.place(relx=0.5, rely=0.515, anchor="n", width=320)
        tk.Label(menu, text="Mulai Petualangan", bg=COLORS["paper"], fg=COLORS["brown"], font=font(15, True)).pack(pady=(14, 8))
        ThemedButton(
            menu,
            "Mulai Baru",
            command=self._start_new_game,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=18, pady=4)
        has_save = self.game.has_save()
        continue_button = ThemedButton(
            menu,
            "Lanjutkan" if has_save else "Lanjutkan (belum ada save)",
            command=self._continue_game,
            bg=COLORS["gold"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        )
        continue_button.pack(fill="x", padx=18, pady=4)
        if not has_save:
            continue_button.set_enabled(False)
            continue_button.set_colors(COLORS["cream_dark"], COLORS["muted"], COLORS["cream_dark"])
        ThemedButton(
            menu,
            "Tentang",
            command=self.show_about_screen,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=18, pady=4)
        ThemedButton(
            menu,
            "Keluar",
            command=self.on_close,
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=18, pady=(4, 16))

    def show_about_screen(self):
        self.current_screen = "ABOUT"
        self._clear_screen()
        frame = tk.Frame(self.screen_container, bg=COLORS["cream"])
        frame.pack(fill="both", expand=True)
        top = tk.Frame(frame, bg=COLORS["brown"])
        top.pack(fill="x")
        tk.Label(top, text="Tentang Prototipe", bg=COLORS["brown"], fg=COLORS["gold_light"], font=font(22, True)).pack(side="left", padx=24, pady=20)
        ThemedButton(
            top,
            "Kembali",
            command=self.show_title_screen,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["shadow"],
            font_size=11,
            bold=True,
        ).pack(side="right", padx=24, pady=20)

        body = tk.Frame(frame, bg=COLORS["cream"])
        body.pack(fill="both", expand=True, padx=60, pady=30)
        tk.Label(body, text="Sunnyvale Chronicles / AMARA", bg=COLORS["cream"], fg=COLORS["brown"], font=font(20, True)).pack(anchor="w")
        text = (
            "Prototipe akademik untuk demonstrasi Pemrograman Berorientasi Objek menggunakan Python dan tkinter.\n\n"
            "PIN demo: 250826 untuk membuka buku harian, 911911 untuk mode samaran.\n\n"
            "Aplikasi ini tidak mengirim data ke server. Progress permainan disimpan secara lokal di data/savegame.json.\n\n"
            "Seluruh fitur yang berkaitan dengan pelaporan, sinyal darurat, dan layanan pendampingan adalah simulasi "
            "untuk keperluan demonstrasi. Tidak ada laporan nyata yang dikirim.\n\n"
            "Nama, cerita, dan karakter dalam permainan bersifat fiktif. Permainan ini tidak menggantikan bantuan "
            "profesional. Jika kamu membutuhkan bantuan nyata, hubungi layanan darurat atau pendampingan di daerahmu.\n\n"
            "Prinsip desain: keselamatan dulu, jujur, pengguna memegang kendali, tidak menghakimi, dan tidak "
            "menjadikan trauma sebagai permainan."
        )
        tk.Label(body, text=text, bg=COLORS["cream"], fg=COLORS["ink"], font=font(11), wraplength=940, justify="left").pack(anchor="w", pady=14)
        card = tk.Frame(body, bg=COLORS["paper"], highlightbackground=COLORS["shadow"], highlightthickness=1, padx=16, pady=12)
        card.pack(fill="x", pady=10)
        tk.Label(card, text="Keterbatasan prototipe", bg=COLORS["paper"], fg=COLORS["brown"], font=font(12, True)).pack(anchor="w")
        limits = (
            "Tidak ada pengiriman laporan nyata, tidak ada GPS nyata, tidak ada enkripsi perangkat keras, "
            "dan tidak ada jaminan anonimitas. Data lokal dapat diakses oleh pemilik perangkat atau pihak yang "
            "memiliki akses ke perangkat tersebut."
        )
        tk.Label(card, text=limits, bg=COLORS["paper"], fg=COLORS["ink"], font=font(10), wraplength=880, justify="left").pack(anchor="w", pady=4)

    def _start_new_game(self):
        if self.game.has_save():
            confirm = messagebox.askyesno(
                "Mulai Baru",
                "Progress tersimpan akan ditimpa. Lanjutkan?",
                parent=self,
            )
            if not confirm:
                return
        self.game.new_game()
        self.worlds = {"village": World("village"), "home": World("home")}
        self._start_game()

    def _continue_game(self):
        if not self.game.has_save():
            return
        try:
            loaded = self.game.load()
        except AmaraBaseError as error:
            messagebox.showerror("Gagal memuat", str(error), parent=self)
            return
        if not loaded:
            self.game.new_game()
        self._start_game()

    def _start_game(self):
        self.current_screen = "GAME"
        self._clear_screen()
        self._sync_world_and_player()
        self.game_started = True
        self._build_game_ui()
        self._save_game(silent=True)
        self.focus_set()

    def _sync_world_and_player(self):
        map_name = self.game.state.map_name
        if map_name not in self.worlds:
            map_name = "village"
            self.game.state.map_name = map_name
        self.world = self.worlds[map_name]
        x = self.game.state.player_x
        y = self.game.state.player_y
        if not self.world.can_move(x, y):
            x, y = self.world.spawn
        self.player = {
            "x": float(x),
            "y": float(y),
            "tx": None,
            "ty": None,
            "speed": 4.6,
            "step": 0.0,
            "moving": False,
            "stuck": 0,
        }
        self.game.state.player_x = self.player["x"]
        self.game.state.player_y = self.player["y"]
        self.nearby = None
        self.cam = self.world.camera(self.player["x"], self.player["y"])

    def _build_game_ui(self):
        self.game_frame = tk.Frame(self.screen_container, bg=COLORS["cream"])
        self.game_frame.pack(fill="both", expand=True)

        hud = tk.Frame(self.game_frame, bg=COLORS["brown"])
        hud.pack(fill="x")
        left = tk.Frame(hud, bg=COLORS["brown"])
        left.pack(side="left", padx=18, pady=6)
        tk.Label(left, text="LEMBAH AMARA", bg=COLORS["brown"], fg=COLORS["gold_light"], font=font(15, True)).pack(anchor="w")
        self.day_var = tk.StringVar(value="Hari 1")
        tk.Label(left, textvariable=self.day_var, bg=COLORS["brown"], fg=COLORS["cream"], font=font(9)).pack(anchor="w")

        right = tk.Frame(hud, bg=COLORS["brown"])
        right.pack(side="right", padx=16, pady=12)
        self.level_var = tk.StringVar(value="Lv 1 - 0/100 XP")
        self.coins_var = tk.StringVar(value="120 koin")
        self.gems_var = tk.StringVar(value="3 permata")
        tk.Label(right, textvariable=self.level_var, bg=COLORS["brown"], fg=COLORS["gold_light"], font=font(10, True)).pack(side="left", padx=8)
        tk.Label(right, textvariable=self.coins_var, bg=COLORS["brown"], fg=COLORS["gold"], font=font(10, True)).pack(side="left", padx=8)
        tk.Label(right, textvariable=self.gems_var, bg=COLORS["brown"], fg=COLORS["sky"], font=font(10, True)).pack(side="left", padx=8)
        ThemedButton(
            right,
            "Menu",
            command=self.toggle_pause,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=10,
            bold=True,
            padx=12,
            pady=6,
        ).pack(side="left", padx=(12, 0))

        self.canvas_area = tk.Frame(self.game_frame, width=VIEW_W, height=VIEW_H, bg="#6FBF52")
        self.canvas_area.pack(fill="both", expand=True)
        self.canvas_area.pack_propagate(False)
        self.canvas = tk.Canvas(self.canvas_area, width=VIEW_W, height=VIEW_H, bg="#6FBF52", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<FocusIn>", lambda event: self.keys_pressed.clear())
        self.canvas.bind("<FocusOut>", lambda event: self.keys_pressed.clear())

        self.notice_label = tk.Label(
            self.canvas_area,
            text="",
            bg=COLORS["gold_light"],
            fg=COLORS["ink"],
            font=font(10, True),
            padx=12,
            pady=5,
        )
        self.notice_label.place(relx=0.5, y=12, anchor="n")
        self.notice_label.place_forget()

        bottom = tk.Frame(self.game_frame, bg=COLORS["paper"], highlightbackground=COLORS["shadow"], highlightthickness=1)
        bottom.pack(side="bottom", fill="x", before=self.canvas_area)
        info = tk.Frame(bottom, bg=COLORS["paper"])
        info.pack(side="left", fill="both", expand=True, padx=18, pady=6)
        self.location_var = tk.StringVar(value=self.world.name)
        self.quest_var = tk.StringVar(value="")
        self.inventory_var = tk.StringVar(value="")
        tk.Label(info, textvariable=self.location_var, bg=COLORS["paper"], fg=COLORS["brown"], font=font(12, True)).pack(anchor="w")
        tk.Label(info, textvariable=self.quest_var, bg=COLORS["paper"], fg=COLORS["ink_soft"], font=font(9)).pack(anchor="w", pady=(2, 0))
        tk.Label(info, textvariable=self.inventory_var, bg=COLORS["paper"], fg=COLORS["muted"], font=font(9)).pack(anchor="w", pady=(2, 0))

        actions = tk.Frame(bottom, bg=COLORS["paper"])
        actions.pack(side="right", padx=18, pady=6, before=info)
        self.action_button = ThemedButton(
            actions,
            "Aksi",
            command=self.interact,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
            width=24,
        )
        self.action_button.pack(anchor="e")
        tk.Label(
            actions,
            text="WASD / Panah: bergerak - Spasi: interaksi - Esc: menu",
            bg=COLORS["paper"],
            fg=COLORS["muted"],
            font=font(8),
        ).pack(anchor="e", pady=(2, 0))

        self._action_text = ""
        self._update_hud()
        self._render_game()
        self._ensure_loop()
        self.canvas.focus_set()

    def _ensure_loop(self):
        if self._loop_after is None and not self.closing:
            self._loop_after = self.after(33, self._game_loop)

    def _game_loop(self):
        self._loop_after = None
        if self.closing:
            return
        if self.current_screen == "GAME" and not self.paused and self.canvas is not None and self.world is not None:
            self.frame_count += 1
            self._update_movement()
            self.world.update(self.frame_count)
            self.nearby = self._find_nearby()
            if self.frame_count % 3 == 0:
                self._update_hud()
            self._render_game()
        self._loop_after = self.after(33, self._game_loop)

    def _render_game(self):
        if self.canvas is None:
            return
        self.cam = self.world.camera(self.player["x"], self.player["y"])
        cam_x, cam_y = self.cam
        self.canvas.delete("all")
        self.world.draw(self.canvas, cam_x, cam_y, self.player, self.game, self.frame_count, self.nearby)
        if self.player["tx"] is not None and self.player["ty"] is not None:
            marker_x = self.player["tx"] - cam_x
            marker_y = self.player["ty"] - cam_y
            self.canvas.create_oval(
                marker_x - 9,
                marker_y - 9,
                marker_x + 9,
                marker_y + 9,
                outline=COLORS["gold_light"],
                width=2,
            )

    def _update_movement(self):
        if self.dialogue is not None:
            return
        if self.player["tx"] is not None and self.player["ty"] is not None:
            dx = self.player["tx"] - self.player["x"]
            dy = self.player["ty"] - self.player["y"]
            distance = math.hypot(dx, dy)
            if distance < 6:
                self.player["tx"] = None
                self.player["ty"] = None
                self.player["moving"] = False
                self.player["stuck"] = 0
                return
            step = min(self.player["speed"], distance)
            moved = self._move_player(dx / distance * step, dy / distance * step)
            self.player["step"] += 0.22
            self.player["moving"] = True
            if moved:
                self.player["stuck"] = 0
            else:
                self.player["stuck"] += 1
                if self.player["stuck"] > 24:
                    self.player["tx"] = None
                    self.player["ty"] = None
                    self.player["stuck"] = 0
                    self.notify("Jalan itu terhalang.")
            return

        dx = 0.0
        dy = 0.0
        if "a" in self.keys_pressed or "left" in self.keys_pressed:
            dx -= 1.0
        if "d" in self.keys_pressed or "right" in self.keys_pressed:
            dx += 1.0
        if "w" in self.keys_pressed or "up" in self.keys_pressed:
            dy -= 1.0
        if "s" in self.keys_pressed or "down" in self.keys_pressed:
            dy += 1.0
        if dx == 0.0 and dy == 0.0:
            self.player["moving"] = False
            return
        if dx != 0.0 and dy != 0.0:
            dx *= 0.70710678118
            dy *= 0.70710678118
        self._move_player(dx * self.player["speed"], dy * self.player["speed"])
        self.player["step"] += 0.25
        self.player["moving"] = True

    def _move_player(self, dx, dy):
        moved = False
        if dx != 0.0:
            next_x = self.player["x"] + dx
            if self.world.can_move(next_x, self.player["y"]):
                self.player["x"] = next_x
                moved = True
        if dy != 0.0:
            next_y = self.player["y"] + dy
            if self.world.can_move(self.player["x"], next_y):
                self.player["y"] = next_y
                moved = True
        if moved:
            self.game.state.player_x = self.player["x"]
            self.game.state.player_y = self.player["y"]
        return moved

    def _find_nearby(self):
        best = None
        best_distance = 999999.0
        for item in self.world.interactables():
            distance = math.hypot(item["x"] - self.player["x"], item["y"] - self.player["y"])
            if distance <= item["radius"] and distance < best_distance:
                best = item
                best_distance = distance
        return best

    def _update_hud(self):
        state = self.game.state
        self.day_var.set("Hari {}".format(state.day))
        self.level_var.set("Lv {} - {}/100 XP".format(state.level, state.xp))
        self.coins_var.set("{} koin".format(state.coins))
        self.gems_var.set("{} permata".format(state.gems))
        self.location_var.set(self.world.name)
        self.quest_var.set(self.game.quest_status_text())
        self.inventory_var.set(self.game.inventory_text())
        if self.action_button is not None:
            text = self.nearby["label"] if self.nearby is not None else "Aksi"
            if text != self._action_text:
                self._action_text = text
                self.action_button.set_text(text)

    def _on_canvas_click(self, event):
        if self.current_screen != "GAME" or self.paused:
            return
        self.canvas.focus_set()
        if self.dialogue is not None:
            return
        cam_x, cam_y = self.world.camera(self.player["x"], self.player["y"])
        self.player["tx"] = event.x + cam_x
        self.player["ty"] = event.y + cam_y
        self.player["stuck"] = 0

    def _on_key_down(self, event):
        key = event.keysym
        if key == "Escape":
            self._on_escape()
            return
        if self.current_screen != "GAME" or self.paused:
            return
        if self.dialogue is not None:
            return
        if key in ("space", "Return"):
            self.interact()
            return
        normalized = key.lower()
        if normalized == "e":
            self.interact()
            return
        if normalized in ("w", "a", "s", "d", "up", "down", "left", "right"):
            self.keys_pressed.add(normalized)
            self.player["tx"] = None
            self.player["ty"] = None

    def _on_key_up(self, event):
        normalized = event.keysym.lower()
        self.keys_pressed.discard(normalized)

    def _on_escape(self):
        if self.current_screen == "SAFE_ROOM":
            self.exit_safe_room()
            return
        if self.current_screen == "DECOY":
            self.exit_decoy()
            return
        if self.current_screen == "GAME":
            if self.dialogue is not None:
                self._close_dialogue()
                return
            self.toggle_pause()
            return
        if self.current_screen == "ABOUT":
            self.show_title_screen()

    def interact(self):
        if self.current_screen != "GAME" or self.paused or self.dialogue is not None:
            return
        if self.nearby is None:
            self.notify("Tidak ada yang bisa dilakukan di sini.")
            return
        kind = self.nearby["kind"]
        if kind == "npc":
            npc = self._find_npc(self.nearby["id"])
            if npc is not None:
                self._start_dialogue(npc)
            return
        if kind == "desk":
            self._open_journal()
            return
        if kind == "bed":
            self._sleep()
            return
        if kind == "door_home":
            self._enter_map("home")
            return
        if kind == "door_village":
            self._enter_map("village")
            return
        if kind == "cow":
            cow = self.nearby.get("_ref")
            if cow is not None and self.world.milk_cow(cow):
                total = self.game.collect_milk()
                self.world.spawn_float(cow["x"], cow["y"] - 40, "+1 Susu", COLORS["white"])
                self._save_game(silent=True)
                self.notify("Susu diperah. Total susu: {}".format(total))
            else:
                self.notify("Sapi sedang beristirahat.")
            return
        if kind == "wheat":
            plot = self.nearby.get("_ref")
            if plot is not None and self.world.harvest_wheat(plot):
                total = self.game.collect_wheat()
                self.world.spawn_float(plot["x"], plot["y"] - 30, "+1 Gandum", COLORS["gold_light"])
                self._save_game(silent=True)
                self.notify("Gandum dipanen. Total gandum: {}".format(total))
            else:
                self.notify("Gandum belum siap panen.")

    def _find_npc(self, npc_id):
        for npc in self.world.npcs:
            if npc["id"] == npc_id:
                return npc
        return None

    def _open_journal(self):
        self.keys_pressed.clear()
        self.player["tx"] = None
        self.player["ty"] = None
        JournalLockDialog(self, self.game, self.show_safe_room, self.show_decoy)

    def show_safe_room(self):
        if not self.controller.is_unlocked:
            self.notify("Buku harian belum terbuka.")
            return
        if self.safe_frame is not None:
            self.safe_frame.cleanup()
            self.safe_frame.destroy()
            self.safe_frame = None
        if self.game_frame is not None:
            self.game_frame.pack_forget()
        self.current_screen = "SAFE_ROOM"
        self.keys_pressed.clear()
        self.paused = False
        self.safe_frame = SafeRoomScreen(self.screen_container, self, self.controller, self.game)
        self.safe_frame.pack(fill="both", expand=True)
        self.focus_set()

    def exit_safe_room(self):
        if self.safe_frame is not None:
            self.safe_frame.cleanup()
            self.safe_frame.destroy()
            self.safe_frame = None
        self.controller.lock()
        self.current_screen = "GAME"
        self.paused = False
        if self.game_frame is not None:
            self.game_frame.pack(fill="both", expand=True)
            self.game_frame.tkraise()
        self._action_text = ""
        self._update_hud()
        self._render_game()
        self.focus_set()
        self.notify("Kamu kembali ke desa.")

    def show_decoy(self):
        if self.decoy_frame is not None:
            self.decoy_frame.destroy()
            self.decoy_frame = None
        if self.game_frame is not None:
            self.game_frame.pack_forget()
        self.current_screen = "DECOY"
        self.keys_pressed.clear()
        self.paused = False
        self.decoy_frame = DecoyScreen(self.screen_container, self, self.game)
        self.decoy_frame.pack(fill="both", expand=True)
        self.focus_set()

    def exit_decoy(self):
        if self.decoy_frame is not None:
            self.decoy_frame.destroy()
            self.decoy_frame = None
        self.controller.lock()
        self.current_screen = "GAME"
        self.paused = False
        if self.game_frame is not None:
            self.game_frame.pack(fill="both", expand=True)
            self.game_frame.tkraise()
        self._action_text = ""
        self._update_hud()
        self._render_game()
        self.focus_set()
        self.notify("Kamu kembali ke desa.")

    def _enter_map(self, map_name):
        selected = "home" if map_name == "home" else "village"
        self.world = self.worlds[selected]
        if selected == "home":
            x, y = self.world.spawn
            message = "Kamu masuk ke rumah."
        else:
            x, y = 250.0, 440.0
            if not self.world.can_move(x, y):
                x, y = self.world.spawn
            message = "Kamu kembali ke desa."
        self.player["x"] = float(x)
        self.player["y"] = float(y)
        self.player["tx"] = None
        self.player["ty"] = None
        self.player["stuck"] = 0
        self.player["moving"] = False
        self.game.state.map_name = selected
        self.game.state.player_x = self.player["x"]
        self.game.state.player_y = self.player["y"]
        self.nearby = None
        self.keys_pressed.clear()
        self._save_game(silent=True)
        self._action_text = ""
        self._render_game()
        self.notify(message)

    def _sleep(self):
        try:
            self.game.advance_day()
            self.game.save()
        except AmaraBaseError as error:
            self.notify(str(error), COLORS["red"])
            return
        self._update_hud()
        self.notify("Kamu tidur nyenyak. Hari {} dimulai. Progress tersimpan.".format(self.game.state.day))

    def _dialogue_key(self, npc_id):
        stage = self.game.state.quest_stage
        if npc_id == "pak_rt":
            if stage == "not_started":
                return "not_started"
            if stage == "completed":
                return "completed"
            return "ready" if self.game.quest_ready() else "started"
        if npc_id == "bu_warung":
            if stage == "not_started":
                return "not_started"
            if stage == "completed":
                return "completed"
            return "started_ready" if self.game.quest_ready() else "started_insufficient"
        return "default"

    def _format_values(self):
        inventory = self.game.state.inventory
        return {
            "wheat": inventory.get("wheat", 0),
            "milk": inventory.get("milk", 0),
            "need_wheat": QUEST_REQUIREMENTS["wheat"],
            "need_milk": QUEST_REQUIREMENTS["milk"],
            "reward_coins": QUEST_REWARD_COINS,
            "reward_xp": QUEST_REWARD_XP,
        }

    def _start_dialogue(self, npc):
        key = self._dialogue_key(npc["id"])
        block = DIALOGUES[npc["id"]][key]
        lines = [line.format(**self._format_values()) for line in block["lines"]]
        if self.dialogue is not None:
            self.dialogue.destroy()
            self.dialogue = None
        self.dialogue = DialogueBox(self.canvas_area, self._on_dialogue_close)
        self.dialogue.place(relx=0.5, rely=1.0, anchor="s", y=-12, relwidth=0.96)
        self.dialogue.show(npc, lines, list(block["choices"]), self._on_dialogue_choice)
        if self.action_button is not None:
            self.action_button.set_enabled(False)
        self.keys_pressed.clear()

    def _on_dialogue_choice(self, action):
        if action == "accept_quest":
            if self.game.start_quest():
                self._save_game(silent=True)
                self.notify("Misi baru: {}".format(QUEST_TITLE))
            self._close_dialogue()
            return
        if action == "complete_quest":
            result = self.game.complete_quest()
            if result is not None:
                self.notify("Misi selesai! +{} koin, +{} XP.".format(result["coins"], result["xp"]))
            else:
                self.notify("Bahan belum cukup.")
            self._close_dialogue()
            return
        if action == "village_news":
            npc = self._find_npc("sari")
            block = DIALOGUES["sari"]["village_news"]
            lines = [line.format(**self._format_values()) for line in block["lines"]]
            if self.dialogue is not None:
                self.dialogue.show(npc, lines, list(block["choices"]), self._on_dialogue_choice)

    def _close_dialogue(self):
        if self.dialogue is not None:
            self.dialogue.close()
        else:
            self._on_dialogue_close()

    def _on_dialogue_close(self):
        self.dialogue = None
        if self.action_button is not None:
            self.action_button.set_enabled(True)
        self.keys_pressed.clear()

    def toggle_pause(self):
        if self.pause_window is not None and self.pause_window.winfo_exists():
            self._close_pause()
            return
        self._open_pause()

    def _open_pause(self):
        if self.current_screen != "GAME" or self.dialogue is not None:
            return
        self.paused = True
        self.keys_pressed.clear()
        self.player["tx"] = None
        self.player["ty"] = None
        window = tk.Toplevel(self)
        self.pause_window = window
        window.title("Menu")
        window.configure(bg=COLORS["cream"])
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()
        window.protocol("WM_DELETE_WINDOW", self._close_pause)
        window.bind("<Escape>", lambda event: self._close_pause())
        center_window(window, self, 400, 500)

        panel = tk.Frame(window, bg=COLORS["paper"], highlightbackground=COLORS["brown_light"], highlightthickness=3)
        panel.pack(fill="both", expand=True, padx=10, pady=10)
        tk.Label(panel, text="Jeda Sejenak", bg=COLORS["paper"], fg=COLORS["brown"], font=font(18, True)).pack(pady=(16, 2))
        tk.Label(panel, text="Desa menunggumu.", bg=COLORS["paper"], fg=COLORS["muted"], font=font(10)).pack(pady=(0, 12))

        ThemedButton(
            panel,
            "Lanjutkan",
            command=self._close_pause,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=22, pady=4)
        ThemedButton(
            panel,
            "Simpan Progress",
            command=self._pause_save,
            bg=COLORS["gold"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=22, pady=4)
        ThemedButton(
            panel,
            "Kembali ke Judul",
            command=self._pause_to_title,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=22, pady=4)
        ThemedButton(
            panel,
            "Keluar Aplikasi",
            command=self.on_close,
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=12,
            bold=True,
            padx=20,
            pady=9,
        ).pack(fill="x", padx=22, pady=(4, 12))
        self.pause_status = tk.Label(panel, text="", bg=COLORS["paper"], fg=COLORS["green_dark"], font=font(10, True))
        self.pause_status.pack(pady=(0, 10))
        window.lift()
        window.focus_force()

    def _pause_save(self):
        if self._save_game(silent=True):
            if self.pause_status is not None and self.pause_status.winfo_exists():
                self.pause_status.configure(text="Progress tersimpan.", fg=COLORS["green_dark"])
        else:
            if self.pause_status is not None and self.pause_status.winfo_exists():
                self.pause_status.configure(text="Gagal menyimpan progress.", fg=COLORS["red"])

    def _pause_to_title(self):
        self._save_game(silent=True)
        self._close_pause()
        self.show_title_screen()

    def _close_pause(self):
        self.paused = False
        if self.pause_window is not None and self.pause_window.winfo_exists():
            self.pause_window.destroy()
        self.pause_window = None
        self.pause_status = None
        if self.current_screen == "GAME":
            self.focus_set()

    def notify(self, text, color=None):
        if self.notice_label is None or not self.notice_label.winfo_exists():
            return
        self.notice_token += 1
        token = self.notice_token
        fg = COLORS["white"] if color == COLORS["red"] else COLORS["ink"]
        self.notice_label.configure(text=text, bg=color or COLORS["gold_light"], fg=fg)
        self.notice_label.place(relx=0.5, y=12, anchor="n")
        if self.notice_after is not None:
            try:
                self.after_cancel(self.notice_after)
            except Exception:
                pass
        self.notice_after = self.after(2600, lambda: self._clear_notice(token))

    def _clear_notice(self, token):
        self.notice_after = None
        if token != self.notice_token:
            return
        if self.notice_label is not None and self.notice_label.winfo_exists():
            self.notice_label.configure(text="")
            self.notice_label.place_forget()

    def _save_game(self, silent=False):
        try:
            self.game.save()
        except AmaraBaseError as error:
            if not silent:
                self.notify(str(error), COLORS["red"])
            return False
        if not silent:
            self.notify("Progress tersimpan.")
        return True
