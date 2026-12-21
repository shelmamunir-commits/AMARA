import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from content.game_content import (
    DECOY_ENTRIES,
    SURVEY_CONDITION_LABEL,
    SURVEY_FIELD_LABEL,
    SURVEY_PROMPT,
    SURVEY_TITLE,
    SURVEY_TYPES,
    SURVEY_URGENCY,
    SURVEY_URGENCY_PROMPT,
    append_urgency_note,
    canonical_code,
    survey_label,
)
from exceptions.amara_exceptions import AmaraBaseError, AuthenticationLockoutError
from gui.theme import COLORS, Card, ScrollFrame, TabView, ThemedButton, center_window, font
from models.emergency_report import StandardAnonymousReport
from models.safety_plan import SafetyPlan, SafetyPlanReport, TrustedContact

SURVEY_LABEL_TO_CODE = {item["label"]: item["code"] for item in SURVEY_TYPES}


class JournalLockDialog(tk.Toplevel):
    def __init__(self, parent, game, on_primary, on_decoy):
        super().__init__(parent)
        self.game = game
        self.on_primary = on_primary
        self.on_decoy = on_decoy
        self.title("Buku Harian")
        self.configure(bg=COLORS["cream"])
        self.resizable(False, False)
        self.transient(parent)
        center_window(self, parent, 460, 400)
        self.grab_set()

        card = tk.Frame(self, bg=COLORS["paper"], highlightbackground=COLORS["brown_light"], highlightthickness=3)
        card.pack(fill="both", expand=True, padx=10, pady=10)

        lock_canvas = tk.Canvas(card, width=64, height=64, bg=COLORS["paper"], highlightthickness=0)
        lock_canvas.pack(pady=(16, 4))
        lock_canvas.create_rectangle(14, 26, 50, 56, fill=COLORS["gold"], outline=COLORS["brown_light"], width=2)
        lock_canvas.create_arc(20, 8, 44, 36, start=0, extent=180, style="arc", outline=COLORS["brown_light"], width=3)
        lock_canvas.create_oval(29, 36, 35, 42, fill=COLORS["brown"], outline="")

        tk.Label(card, text="Buku ini terkunci", bg=COLORS["paper"], fg=COLORS["brown"], font=font(16, True)).pack(pady=(0, 2))
        tk.Label(card, text="Masukkan kunci 6 angka.", bg=COLORS["paper"], fg=COLORS["muted"], font=font(11)).pack(pady=(0, 10))

        self.pin_var = tk.StringVar()
        entry = tk.Entry(
            card,
            textvariable=self.pin_var,
            show="*",
            justify="center",
            font=font(18, True),
            bg=COLORS["white"],
            fg=COLORS["ink"],
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=2,
            width=12,
        )
        entry.pack(pady=4)
        entry.focus_set()

        self.status = tk.Label(card, text="", bg=COLORS["paper"], fg=COLORS["red"], font=font(10))
        self.status.pack(pady=4)

        buttons = tk.Frame(card, bg=COLORS["paper"])
        buttons.pack(pady=6)
        ThemedButton(
            buttons,
            "Buka",
            command=self.submit,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=11,
            bold=True,
        ).pack(side="left", padx=4)
        ThemedButton(
            buttons,
            "Batal",
            command=self.destroy,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["shadow"],
            font_size=11,
        ).pack(side="left", padx=4)

        self.bind("<Return>", lambda event: self.submit())
        self.bind("<Escape>", lambda event: self.destroy())

    def submit(self):
        pin = self.pin_var.get().strip()
        if not pin.isdigit() or len(pin) != 6:
            self.status.configure(text="Kunci terdiri dari 6 angka.", fg=COLORS["red"])
            return
        try:
            result = self.game.authenticate_journal(pin)
        except AuthenticationLockoutError:
            self.status.configure(text="Buku ini sedang tidak bisa dibuka. Coba lagi nanti.", fg=COLORS["red"])
            return
        except AmaraBaseError as error:
            self.status.configure(text=str(error), fg=COLORS["red"])
            return
        mode = result.get("mode")
        self.destroy()
        if mode == "SAFE_ROOM":
            self.on_primary()
        else:
            self.on_decoy()


class SafeRoomScreen(tk.Frame):
    def __init__(self, master, app, controller, game):
        super().__init__(master, bg=COLORS["cream"])
        self.app = app
        self.controller = controller
        self.game = game
        self.contacts = []
        self.breath_running = False
        self.breath_phase = 0
        self.breath_tick = 0
        self.breath_after = None
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=COLORS["brown"])
        top.pack(fill="x")
        title_frame = tk.Frame(top, bg=COLORS["brown"])
        title_frame.pack(side="left", padx=22, pady=12)
        tk.Label(title_frame, text="Ruang Amara", bg=COLORS["brown"], fg=COLORS["gold_light"], font=font(22, True)).pack(anchor="w")
        tk.Label(
            title_frame,
            text="Ruang aman. Kamu bisa berhenti, melewati, atau keluar kapan saja.",
            bg=COLORS["brown"],
            fg=COLORS["cream"],
            font=font(11),
        ).pack(anchor="w")
        ThemedButton(
            top,
            "Keluar Cepat (Esc)",
            command=self.app.exit_safe_room,
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=12,
            bold=True,
            padx=16,
            pady=9,
        ).pack(side="right", padx=22, pady=20)

        warning = tk.Label(
            self,
            text="Peringatan: ruang ini berisi catatan sensitif. Kamu dapat berhenti kapan saja.",
            bg=COLORS["gold_light"],
            fg=COLORS["ink"],
            font=font(10, True),
            padx=14,
            pady=6,
        )
        warning.pack(fill="x", padx=18, pady=(10, 0))

        self.tabs = TabView(
            self,
            [
                ("catatan", "Survei"),
                ("rencana", "Rencana Aman"),
                ("layanan", "Layanan"),
                ("mercusuar", "Mercusuar"),
                ("tenang", "Tenang"),
                ("tentang", "Tentang"),
            ],
            bg=COLORS["cream"],
            active_bg=COLORS["green"],
            idle_bg=COLORS["cream_dark"],
        )
        self.tabs.pack(fill="both", expand=True, padx=18, pady=8)

        self._build_notes_tab()
        self._build_plan_tab()
        self._build_directory_tab()
        self._build_sos_tab()
        self._build_calm_tab()
        self._build_about_tab()

    def _tab_frame(self, key):
        frame = tk.Frame(self.tabs.content, bg=COLORS["cream"])
        self.tabs.add_tab(key, frame)
        return frame

    def _build_notes_tab(self):
        frame = self._tab_frame("catatan")
        tk.Label(frame, text=SURVEY_TITLE, bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(6, 0))
        tk.Label(
            frame,
            text=SURVEY_PROMPT + " Catatan tersimpan lokal dan terenkripsi.",
            bg=COLORS["cream"],
            fg=COLORS["muted"],
            font=font(10),
        ).pack(anchor="w", pady=(0, 8))

        row = tk.Frame(frame, bg=COLORS["cream"])
        row.pack(fill="x", pady=4)
        tk.Label(row, text=SURVEY_CONDITION_LABEL + ":", bg=COLORS["cream"], fg=COLORS["ink"], font=font(11, True)).pack(side="left")
        self.category_var = tk.StringVar(value=SURVEY_TYPES[0]["label"])
        category_menu = tk.OptionMenu(
            row,
            self.category_var,
            *[item["label"] for item in SURVEY_TYPES],
        )
        category_menu.configure(bg=COLORS["white"], fg=COLORS["ink"], font=font(10), highlightthickness=1, relief="flat")
        category_menu["menu"].configure(bg=COLORS["white"], fg=COLORS["ink"], font=font(10))
        category_menu.pack(side="left", padx=8)

        urgency_row = tk.Frame(frame, bg=COLORS["cream"])
        urgency_row.pack(fill="x", pady=4)
        tk.Label(urgency_row, text=SURVEY_URGENCY_PROMPT, bg=COLORS["cream"], fg=COLORS["ink"], font=font(11, True)).pack(side="left")
        self.urgency_var = tk.StringVar(value=SURVEY_URGENCY[1]["label"])
        urgency_menu = tk.OptionMenu(
            urgency_row,
            self.urgency_var,
            *[option["label"] for option in SURVEY_URGENCY],
        )
        urgency_menu.configure(bg=COLORS["white"], fg=COLORS["ink"], font=font(10), highlightthickness=1, relief="flat")
        urgency_menu["menu"].configure(bg=COLORS["white"], fg=COLORS["ink"], font=font(10))
        urgency_menu.pack(side="left", padx=8)

        tk.Label(frame, text=SURVEY_FIELD_LABEL, bg=COLORS["cream"], fg=COLORS["ink"], font=font(11, True)).pack(anchor="w", pady=(6, 2))
        self.note_text = tk.Text(
            frame,
            height=8,
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=font(11),
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=1,
            wrap="word",
            padx=10,
            pady=8,
        )
        self.note_text.pack(fill="x")

        actions = tk.Frame(frame, bg=COLORS["cream"])
        actions.pack(fill="x", pady=8)
        ThemedButton(
            actions,
            "Simpan Catatan",
            command=self.save_note,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=11,
            bold=True,
        ).pack(side="left", padx=(0, 8))
        ThemedButton(
            actions,
            "Lihat Catatan",
            command=self.view_notes,
            bg=COLORS["gold"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=11,
            bold=True,
        ).pack(side="left")
        self.notes_status = tk.Label(frame, text="", bg=COLORS["cream"], fg=COLORS["green_dark"], font=font(10, True), wraplength=900, justify="left")
        self.notes_status.pack(anchor="w", pady=4)

    def _build_plan_tab(self):
        frame = self._tab_frame("rencana")
        scroll = ScrollFrame(frame, bg=COLORS["cream"])
        scroll.pack(fill="both", expand=True)
        body = scroll.body

        tk.Label(body, text="Rencana Aman", bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(4, 0))
        tk.Label(
            body,
            text="Rencana ini tersimpan lokal. Sesuaikan dengan situasimu. Tidak ada jawaban yang wajib.",
            bg=COLORS["cream"],
            fg=COLORS["muted"],
            font=font(10),
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        contact_card = Card(body, bg=COLORS["paper"], border=COLORS["shadow"], padx=12, pady=10)
        contact_card.pack(fill="x", pady=6)
        tk.Label(contact_card, text="Kontak Tepercaya", bg=COLORS["paper"], fg=COLORS["ink"], font=font(12, True)).pack(anchor="w")
        contact_row = tk.Frame(contact_card, bg=COLORS["paper"])
        contact_row.pack(fill="x", pady=4)
        self.contact_name = self._entry(contact_row, "Nama", 16)
        self.contact_phone = self._entry(contact_row, "Nomor", 16)
        self.contact_relation = self._entry(contact_row, "Hubungan", 14)
        ThemedButton(
            contact_row,
            "Tambah",
            command=self.add_contact,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=10,
            bold=True,
        ).pack(side="left", padx=4, pady=(18, 0))
        self.contact_list = tk.Listbox(
            contact_card,
            height=4,
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=font(10),
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=1,
        )
        self.contact_list.pack(fill="x", pady=4)
        ThemedButton(
            contact_card,
            "Hapus Kontak Terpilih",
            command=self.remove_contact,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["shadow"],
            font_size=10,
        ).pack(anchor="w")

        self.safe_places_text = self._labelled_text(body, "Tempat aman (satu per baris)", 4)
        self.documents_text = self._labelled_text(body, "Dokumen penting (satu per baris)", 4)

        code_card = Card(body, bg=COLORS["paper"], border=COLORS["shadow"], padx=12, pady=10)
        code_card.pack(fill="x", pady=6)
        tk.Label(code_card, text="Kata sandi atau kode aman", bg=COLORS["paper"], fg=COLORS["ink"], font=font(11, True)).pack(anchor="w")
        self.code_word_entry = tk.Entry(
            code_card,
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=font(11),
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=1,
        )
        self.code_word_entry.pack(fill="x", pady=4)

        self.plan_notes_text = self._labelled_text(body, "Catatan tambahan", 4)

        actions = tk.Frame(body, bg=COLORS["cream"])
        actions.pack(fill="x", pady=8)
        ThemedButton(
            actions,
            "Simpan Rencana",
            command=self.save_plan,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=11,
            bold=True,
        ).pack(side="left", padx=(0, 8))
        ThemedButton(
            actions,
            "Muat Rencana",
            command=self.load_plan,
            bg=COLORS["gold"],
            fg=COLORS["ink"],
            hover=COLORS["gold_light"],
            font_size=11,
            bold=True,
        ).pack(side="left")
        self.plan_status = tk.Label(body, text="", bg=COLORS["cream"], fg=COLORS["green_dark"], font=font(10, True), wraplength=900, justify="left")
        self.plan_status.pack(anchor="w", pady=4)

    def _build_directory_tab(self):
        frame = self._tab_frame("layanan")
        scroll = ScrollFrame(frame, bg=COLORS["cream"])
        scroll.pack(fill="both", expand=True)
        body = scroll.body

        tk.Label(body, text="Layanan Pendamping", bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(4, 0))
        tk.Label(
            body,
            text="Nomor dapat berubah. Verifikasi ulang. Jika dalam bahaya langsung, hubungi 112 atau 110.",
            bg=COLORS["cream"],
            fg=COLORS["muted"],
            font=font(10),
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=(0, 6))

        emergency = Card(body, bg="#FCE8E6", border="#E6B0AA", padx=12, pady=10)
        emergency.pack(fill="x", pady=6)
        tk.Label(emergency, text="Darurat", bg="#FCE8E6", fg=COLORS["red_dark"], font=font(12, True)).pack(anchor="w")
        tk.Label(emergency, text="112 untuk darurat umum, 110 untuk kepolisian.", bg="#FCE8E6", fg=COLORS["ink"], font=font(10)).pack(anchor="w", pady=2)
        emergency_buttons = tk.Frame(emergency, bg="#FCE8E6")
        emergency_buttons.pack(anchor="w", pady=4)
        ThemedButton(
            emergency_buttons,
            "Telepon 112",
            command=lambda: self.open_phone("112"),
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=10,
            bold=True,
        ).pack(side="left", padx=(0, 6))
        ThemedButton(
            emergency_buttons,
            "Telepon 110",
            command=lambda: self.open_phone("110"),
            bg=COLORS["red_dark"],
            fg=COLORS["white"],
            hover=COLORS["red"],
            font_size=10,
            bold=True,
        ).pack(side="left")

        for partner in self.controller.get_all_partners():
            card = Card(body, bg=COLORS["paper"], border=COLORS["shadow"], padx=12, pady=10)
            card.pack(fill="x", pady=6)
            tk.Label(card, text=partner.name, bg=COLORS["paper"], fg=COLORS["brown"], font=font(12, True)).pack(anchor="w")
            hours = "24 Jam" if partner.is_24_hours else "Jam Kerja"
            tk.Label(
                card,
                text=f"{partner.category} | {partner.contact} | {hours}",
                bg=COLORS["paper"],
                fg=COLORS["ink"],
                font=font(10),
            ).pack(anchor="w", pady=1)
            if partner.notes:
                tk.Label(card, text=partner.notes, bg=COLORS["paper"], fg=COLORS["muted"], font=font(9), wraplength=860, justify="left").pack(anchor="w", pady=1)
            if partner.verified_at:
                tk.Label(card, text=f"Cek terakhir: {partner.verified_at}", bg=COLORS["paper"], fg=COLORS["muted"], font=font(8, italic=True)).pack(anchor="w")
            buttons = tk.Frame(card, bg=COLORS["paper"])
            buttons.pack(anchor="w", pady=(4, 0))
            ThemedButton(
                buttons,
                "Telepon",
                command=lambda number=partner.contact: self.open_phone(number),
                bg=COLORS["green"],
                fg=COLORS["white"],
                hover=COLORS["green_dark"],
                font_size=9,
                bold=True,
            ).pack(side="left", padx=(0, 4))
            if partner.get_whatsapp_link():
                ThemedButton(
                    buttons,
                    "WhatsApp",
                    command=lambda link=partner.get_whatsapp_link(): self.open_url(link),
                    bg="#25D366",
                    fg=COLORS["ink"],
                    hover="#1DA851",
                    font_size=9,
                    bold=True,
                ).pack(side="left", padx=(0, 4))
            if partner.url:
                ThemedButton(
                    buttons,
                    "Buka Situs",
                    command=lambda link=partner.url: self.open_url(link),
                    bg=COLORS["gold"],
                    fg=COLORS["ink"],
                    hover=COLORS["gold_light"],
                    font_size=9,
                    bold=True,
                ).pack(side="left", padx=(0, 4))
            ThemedButton(
                buttons,
                "Salin Nomor",
                command=lambda number=partner.contact: self.copy_number(number),
                bg=COLORS["cream_dark"],
                fg=COLORS["ink"],
                hover=COLORS["shadow"],
                font_size=9,
            ).pack(side="left")

        self.directory_status = tk.Label(body, text="", bg=COLORS["cream"], fg=COLORS["green_dark"], font=font(10, True))
        self.directory_status.pack(anchor="w", pady=6)

    def _build_sos_tab(self):
        scroll = ScrollFrame(self._tab_frame("mercusuar"), bg=COLORS["cream"])
        scroll.pack(fill="both", expand=True)
        frame = scroll.body
        tk.Label(frame, text="Mercusuar Darurat", bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(6, 0))
        badge = tk.Label(
            frame,
            text="SIMULASI",
            bg=COLORS["red"],
            fg=COLORS["white"],
            font=font(10, True),
            padx=10,
            pady=3,
        )
        badge.pack(anchor="w", pady=6)
        tk.Label(
            frame,
            text="Fitur ini tidak mengirim sinyal nyata. Di versi produksi, sinyal hanya dikirim setelah konfigurasi dan konfirmasi.",
            bg=COLORS["cream"],
            fg=COLORS["ink"],
            font=font(11),
            wraplength=900,
            justify="left",
        ).pack(anchor="w", pady=4)

        illustration = tk.Canvas(frame, width=420, height=170, bg=COLORS["cream"], highlightthickness=0)
        illustration.pack(anchor="w", pady=8)
        illustration.create_rectangle(0, 118, 420, 170, fill="#4A9E7A", outline="")
        illustration.create_polygon(150, 118, 180, 40, 210, 118, fill="#FDF3E1", outline=COLORS["brown_light"], width=3)
        illustration.create_rectangle(168, 52, 192, 68, fill="#F6D98A", outline=COLORS["brown_light"], width=2)
        illustration.create_polygon(180, 40, 240, 20, 250, 34, 190, 52, fill="#F6D98A", outline="")
        illustration.create_oval(164, 30, 196, 44, fill=COLORS["red"], outline="")
        illustration.create_text(210, 144, text="Arahkan sinyal ke orang yang kamu percaya.", font=font(10, True), fill=COLORS["white"], width=400)

        ThemedButton(
            frame,
            "Simulasikan Sinyal Darurat",
            command=self.simulate_sos,
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=12,
            bold=True,
            padx=18,
            pady=10,
        ).pack(anchor="w", pady=6)
        self.sos_status = tk.Label(frame, text="", bg=COLORS["cream"], fg=COLORS["brown"], font=font(10, True), wraplength=900, justify="left")
        self.sos_status.pack(anchor="w", pady=6)

        tk.Label(frame, text="Butuh bantuan sekarang?", bg=COLORS["cream"], fg=COLORS["ink"], font=font(11, True)).pack(anchor="w", pady=(8, 2))
        sos_buttons = tk.Frame(frame, bg=COLORS["cream"])
        sos_buttons.pack(anchor="w")
        ThemedButton(
            sos_buttons,
            "Telepon 112",
            command=lambda: self.open_phone("112"),
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=10,
            bold=True,
        ).pack(side="left", padx=(0, 6))
        ThemedButton(
            sos_buttons,
            "WhatsApp SAPA 129",
            command=lambda: self.open_url("https://wa.me/628111129129"),
            bg="#25D366",
            fg=COLORS["ink"],
            hover="#1DA851",
            font_size=10,
            bold=True,
        ).pack(side="left")

    def _build_calm_tab(self):
        frame = self._tab_frame("tenang")
        tk.Label(frame, text="Taman Tenang", bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(6, 0))
        tk.Label(
            frame,
            text="Duduk dengan nyaman. Ikuti lingkaran. Kamu bisa berhenti kapan saja.",
            bg=COLORS["cream"],
            fg=COLORS["muted"],
            font=font(10),
        ).pack(anchor="w", pady=(0, 6))
        self.breath_canvas = tk.Canvas(frame, width=420, height=260, bg=COLORS["cream"], highlightthickness=0)
        self.breath_canvas.pack(anchor="w", pady=4)
        self.breath_canvas.create_oval(40, 20, 380, 240, fill="#E7F0D8", outline="")
        self.breath_circle = self.breath_canvas.create_oval(170, 80, 250, 160, fill="#8BC34A", outline=COLORS["green_dark"], width=2)
        self.breath_label = tk.Label(frame, text="Siap saat kamu siap.", bg=COLORS["cream"], fg=COLORS["green_dark"], font=font(13, True))
        self.breath_label.pack(anchor="w", pady=4)
        buttons = tk.Frame(frame, bg=COLORS["cream"])
        buttons.pack(anchor="w", pady=6)
        self.breath_button = ThemedButton(
            buttons,
            "Mulai",
            command=self.toggle_breath,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=11,
            bold=True,
        )
        self.breath_button.pack(side="left", padx=(0, 6))
        ThemedButton(
            buttons,
            "Kembali ke Desa",
            command=self.app.exit_safe_room,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["shadow"],
            font_size=11,
        ).pack(side="left")

    def _build_about_tab(self):
        frame = self._tab_frame("tentang")
        scroll = ScrollFrame(frame, bg=COLORS["cream"])
        scroll.pack(fill="both", expand=True)
        body = scroll.body
        tk.Label(body, text="Tentang Ruang Amara", bg=COLORS["cream"], fg=COLORS["brown"], font=font(17, True)).pack(anchor="w", pady=(4, 0))
        text = (
            "AMARA adalah prototipe akademik. Aplikasi ini bukan layanan darurat dan bukan pengganti "
            "pendampingan profesional.\n\n"
            "Data catatan dan rencana aman disimpan secara lokal dan terenkripsi. Aplikasi ini tidak "
            "mengirim data ke server. Fitur Mercusuar masih berupa simulasi dan tidak mengirim sinyal nyata.\n\n"
            "Jika perangkat ini dipantau seseorang, gunakan perangkat lain yang lebih aman. Tidak ada "
            "aplikasi yang dapat menjamin anonimitas atau keselamatan sepenuhnya.\n\n"
            "Dalam keadaan darurat, hubungi 112, 110, atau hotline SAPA 129. Untuk menemukan layanan "
            "terdekat, gunakan Direktori Layanan PPA Kementerian PPPA.\n\n"
            "Nomor layanan pada prototipe ini dicek pada Desember 2026. Nomor dan jam layanan dapat berubah.\n\n"
            "Prinsip desain: keselamatan dulu, jujur, kamu memegang kendali, tidak menghakimi, dan "
            "tidak menjadikan trauma sebagai permainan."
        )
        label = tk.Label(body, text=text, bg=COLORS["cream"], fg=COLORS["ink"], font=font(11), wraplength=920, justify="left")
        label.pack(anchor="w", pady=8)

        danger = Card(body, bg="#FCE8E6", border="#E6B0AA", padx=12, pady=10)
        danger.pack(fill="x", pady=8)
        tk.Label(danger, text="Hapus data sensitif", bg="#FCE8E6", fg=COLORS["red_dark"], font=font(12, True)).pack(anchor="w")
        tk.Label(
            danger,
            text="Tindakan ini menghapus semua catatan dan rencana aman dari perangkat. Tidak dapat dibatalkan.",
            bg="#FCE8E6",
            fg=COLORS["ink"],
            font=font(10),
            wraplength=860,
            justify="left",
        ).pack(anchor="w", pady=2)
        ThemedButton(
            danger,
            "Hapus Semua Data Sensitif",
            command=self.wipe_data,
            bg=COLORS["red"],
            fg=COLORS["white"],
            hover=COLORS["red_dark"],
            font_size=10,
            bold=True,
        ).pack(anchor="w", pady=6)
        ThemedButton(
            body,
            "Kunci Ruang Aman",
            command=self.app.exit_safe_room,
            bg=COLORS["brown"],
            fg=COLORS["white"],
            hover=COLORS["ink"],
            font_size=11,
            bold=True,
        ).pack(anchor="w", pady=6)

    def _entry(self, parent, placeholder, width):
        wrapper = tk.Frame(parent, bg=COLORS["paper"])
        wrapper.pack(side="left", padx=4)
        tk.Label(wrapper, text=placeholder, bg=COLORS["paper"], fg=COLORS["muted"], font=font(9)).pack(anchor="w")
        entry = tk.Entry(
            wrapper,
            width=width,
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=font(10),
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=1,
        )
        entry.pack()
        return entry

    def _labelled_text(self, parent, label, height):
        card = Card(parent, bg=COLORS["paper"], border=COLORS["shadow"], padx=12, pady=10)
        card.pack(fill="x", pady=6)
        tk.Label(card, text=label, bg=COLORS["paper"], fg=COLORS["ink"], font=font(11, True)).pack(anchor="w")
        text = tk.Text(
            card,
            height=height,
            bg=COLORS["white"],
            fg=COLORS["ink"],
            font=font(10),
            relief="flat",
            highlightbackground=COLORS["shadow"],
            highlightthickness=1,
            wrap="word",
            padx=8,
            pady=6,
        )
        text.pack(fill="x", pady=4)
        return text

    def add_contact(self):
        name = self.contact_name.get().strip()
        phone = self.contact_phone.get().strip()
        relation = self.contact_relation.get().strip()
        if not name or not phone:
            self.plan_status.configure(text="Nama dan nomor kontak wajib diisi.", fg=COLORS["red"])
            return
        self.contacts.append(TrustedContact(name=name, phone=phone, relation=relation))
        self.contact_list.insert("end", TrustedContact(name=name, phone=phone, relation=relation).label())
        self.contact_name.delete(0, "end")
        self.contact_phone.delete(0, "end")
        self.contact_relation.delete(0, "end")
        self.plan_status.configure(text="Kontak ditambahkan.", fg=COLORS["green_dark"])

    def remove_contact(self):
        selection = self.contact_list.curselection()
        if not selection:
            self.plan_status.configure(text="Pilih kontak yang ingin dihapus.", fg=COLORS["red"])
            return
        index = selection[0]
        self.contact_list.delete(index)
        self.contacts.pop(index)
        self.plan_status.configure(text="Kontak dihapus.", fg=COLORS["ink"])

    def _lines_from_text(self, widget):
        raw = widget.get("1.0", "end").splitlines()
        return [line.strip() for line in raw if line.strip()]

    def save_plan(self):
        plan = SafetyPlan(
            contacts=list(self.contacts),
            safe_places=self._lines_from_text(self.safe_places_text),
            documents=self._lines_from_text(self.documents_text),
            code_word=self.code_word_entry.get().strip(),
            notes=self.plan_notes_text.get("1.0", "end").strip(),
        )
        try:
            report = SafetyPlanReport(plan)
            payload = self.controller.submit_report(report)
            self.plan_status.configure(
                text="Rencana tersimpan lokal dan terenkripsi. ID: {} | {}".format(payload["report_id"], plan.summary()),
                fg=COLORS["green_dark"],
            )
        except AmaraBaseError as error:
            self.plan_status.configure(text=str(error), fg=COLORS["red"])

    def load_plan(self):
        try:
            records = self.controller.read_report_type("SAFETY_PLAN")
        except AmaraBaseError as error:
            self.plan_status.configure(text=str(error), fg=COLORS["red"])
            return
        if not records:
            self.plan_status.configure(text="Belum ada rencana tersimpan.", fg=COLORS["ink"])
            return
        plan_data = records[-1].get("plan", {})
        plan = SafetyPlan.from_dict(plan_data)
        self.contacts = list(plan.contacts)
        self.contact_list.delete(0, "end")
        for contact in self.contacts:
            self.contact_list.insert("end", contact.label())
        self.safe_places_text.delete("1.0", "end")
        self.safe_places_text.insert("1.0", "\n".join(plan.safe_places))
        self.documents_text.delete("1.0", "end")
        self.documents_text.insert("1.0", "\n".join(plan.documents))
        self.code_word_entry.delete(0, "end")
        self.code_word_entry.insert(0, plan.code_word)
        self.plan_notes_text.delete("1.0", "end")
        self.plan_notes_text.insert("1.0", plan.notes)
        self.plan_status.configure(text="Rencana dimuat. Diperbarui: {}".format(plan.updated_at), fg=COLORS["green_dark"])

    def save_note(self):
        chronology = self.note_text.get("1.0", "end").strip()
        if not chronology:
            self.notes_status.configure(text="Tulis catatan dulu sebelum menyimpan.", fg=COLORS["red"])
            return
        category_label = self.category_var.get()
        category = SURVEY_LABEL_TO_CODE.get(category_label, canonical_code(category_label))
        urgency_label = self.urgency_var.get()
        urgency = next((option["value"] for option in SURVEY_URGENCY if option["label"] == urgency_label), "")
        chronology = append_urgency_note(chronology, urgency)
        try:
            report = StandardAnonymousReport(violence_types=[category], chronology=chronology)
            payload = self.controller.submit_report(report)
            total = len(self.controller.read_report_type("STANDARD_ANONYMOUS"))
            self.note_text.delete("1.0", "end")
            self.notes_status.configure(
                text="Tersimpan lokal dan terenkripsi (SIMULASI). ID: {} | Total catatan: {}".format(payload["report_id"], total),
                fg=COLORS["green_dark"],
            )
        except AmaraBaseError as error:
            self.notes_status.configure(text=str(error), fg=COLORS["red"])

    def view_notes(self):
        try:
            records = self.controller.read_report_type("STANDARD_ANONYMOUS")
        except AmaraBaseError as error:
            self.notes_status.configure(text=str(error), fg=COLORS["red"])
            return
        if not records:
            self.notes_status.configure(text="Belum ada catatan tersimpan.", fg=COLORS["ink"])
            return
        window = tk.Toplevel(self)
        window.title("Catatan Tersimpan")
        window.configure(bg=COLORS["cream"])
        center_window(window, self, 720, 520)
        window.transient(self)
        window.bind("<Escape>", lambda event: window.destroy())
        body = tk.Frame(window, bg=COLORS["cream"])
        body.pack(fill="both", expand=True, padx=12, pady=12)
        text = tk.Text(body, bg=COLORS["paper"], fg=COLORS["ink"], font=font(10), wrap="word", padx=12, pady=12, relief="flat")
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        for index, record in enumerate(records, start=1):
            categories = ", ".join(survey_label(str(item)) for item in record.get("violence_types", []))
            text.insert(
                "end",
                "{}. {} | {}\n{}\n\n".format(
                    index,
                    record.get("timestamp", ""),
                    categories,
                    record.get("chronology", ""),
                ),
            )
        text.configure(state="disabled")
        ThemedButton(
            window,
            "Tutup",
            command=window.destroy,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=10,
            bold=True,
        ).pack(side="bottom", pady=(0, 12), before=body)

    def simulate_sos(self):
        try:
            payload = self.game.simulate_sos()
            self.sos_status.configure(
                text="SIMULASI tersimpan lokal. Tidak ada sinyal yang dikirim. ID: {}".format(payload["report_id"]),
                fg=COLORS["brown"],
            )
        except AmaraBaseError as error:
            self.sos_status.configure(text=str(error), fg=COLORS["red"])

    def open_phone(self, number):
        digits = "".join(character for character in number if character.isdigit() or character == "+")
        self.directory_status.configure(text="Membuka panggilan ke {}".format(number), fg=COLORS["ink"])
        webbrowser.open("tel:{}".format(digits))

    def open_url(self, url):
        self.directory_status.configure(text="Membuka tautan layanan.", fg=COLORS["ink"])
        webbrowser.open(url)

    def copy_number(self, number):
        self.clipboard_clear()
        self.clipboard_append(number)
        self.directory_status.configure(text="Nomor disalin: {}".format(number), fg=COLORS["green_dark"])

    def toggle_breath(self):
        if self.breath_running:
            self.stop_breath()
            return
        self.breath_running = True
        self.breath_phase = 0
        self.breath_tick = 0
        self.breath_button.set_text("Berhenti")
        self._breath_step()

    def _breath_step(self):
        if not self.breath_running:
            return
        phases = [
            ("Tarik napas perlahan...", 1.0, 80, 240),
            ("Tahan sebentar...", 1.0, 160, 160),
            ("Buang napas perlahan...", 0.75, 80, 240),
        ]
        label, scale, width, height = phases[self.breath_phase]
        self.breath_label.configure(text=label)
        cx, cy = 210, 130
        self.breath_canvas.coords(
            self.breath_circle,
            cx - width * scale / 2,
            cy - height * scale / 2,
            cx + width * scale / 2,
            cy + height * scale / 2,
        )
        self.breath_tick += 1
        if self.breath_tick >= 4:
            self.breath_tick = 0
            self.breath_phase = (self.breath_phase + 1) % len(phases)
        self.breath_after = self.after(1000, self._breath_step)

    def stop_breath(self):
        self.breath_running = False
        if self.breath_after is not None:
            try:
                self.after_cancel(self.breath_after)
            except Exception:
                pass
            self.breath_after = None
        self.breath_button.set_text("Mulai")
        self.breath_label.configure(text="Siap saat kamu siap.")
        self.breath_canvas.coords(self.breath_circle, 170, 80, 250, 160)

    def wipe_data(self):
        first = messagebox.askyesno(
            "Hapus data sensitif",
            "Semua catatan dan rencana aman akan dihapus dari perangkat. Lanjutkan?",
            parent=self,
        )
        if not first:
            return
        second = messagebox.askyesno(
            "Konfirmasi terakhir",
            "Tindakan ini tidak dapat dibatalkan. Hapus sekarang?",
            parent=self,
        )
        if not second:
            return
        try:
            self.controller.panic_wipe()
        except AmaraBaseError as error:
            messagebox.showerror("Gagal menghapus", str(error), parent=self)
            return
        self.app.exit_safe_room()

    def cleanup(self):
        self.stop_breath()


class DecoyScreen(tk.Frame):
    def __init__(self, master, app, game):
        super().__init__(master, bg=COLORS["cream"])
        self.app = app
        self.game = game
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=COLORS["brown"])
        top.pack(fill="x")
        tk.Label(top, text="Buku Harian", bg=COLORS["brown"], fg=COLORS["gold_light"], font=font(21, True)).pack(side="left", padx=22, pady=16)
        ThemedButton(
            top,
            "Kembali ke Desa",
            command=self.app.exit_decoy,
            bg=COLORS["cream_dark"],
            fg=COLORS["ink"],
            hover=COLORS["shadow"],
            font_size=11,
            bold=True,
        ).pack(side="right", padx=22, pady=20)

        body = tk.Frame(self, bg=COLORS["cream"])
        body.pack(fill="both", expand=True, padx=24, pady=18)

        title = tk.Frame(body, bg=COLORS["cream"])
        title.pack(fill="x")
        tk.Label(title, text="Catatan Harian Awa", bg=COLORS["cream"], fg=COLORS["brown"], font=font(18, True)).pack(side="left")
        tk.Label(title, text="Hari ke-{}".format(self.game.state.day), bg=COLORS["cream"], fg=COLORS["muted"], font=font(11)).pack(side="right")

        card = Card(body, bg=COLORS["paper"], border=COLORS["shadow"], padx=18, pady=16)
        card.pack(fill="both", expand=True, pady=12)
        for entry in DECOY_ENTRIES:
            row = tk.Frame(card, bg=COLORS["paper"])
            row.pack(fill="x", pady=4)
            tk.Label(row, text="-", bg=COLORS["paper"], fg=COLORS["muted"], font=font(12, True)).pack(side="left", padx=(0, 6))
            tk.Label(row, text=entry, bg=COLORS["paper"], fg=COLORS["ink"], font=font(11), wraplength=820, justify="left").pack(side="left")

        reward_card = Card(body, bg="#E7F0D8", border="#B9CDA5", padx=18, pady=14)
        reward_card.pack(fill="x")
        tk.Label(reward_card, text="Hadiah Harian Desa", bg="#E7F0D8", fg=COLORS["green_dark"], font=font(12, True)).pack(anchor="w")
        tk.Label(
            reward_card,
            text="Kunjungi buku harian setiap hari untuk mendapatkan bonus kecil.",
            bg="#E7F0D8",
            fg=COLORS["ink"],
            font=font(10),
        ).pack(anchor="w", pady=2)
        self.reward_status = tk.Label(reward_card, text="", bg="#E7F0D8", fg=COLORS["green_dark"], font=font(10, True))
        self.reward_status.pack(anchor="w", pady=2)
        ThemedButton(
            reward_card,
            "Ambil Hadiah",
            command=self.claim_reward,
            bg=COLORS["green"],
            fg=COLORS["white"],
            hover=COLORS["green_dark"],
            font_size=10,
            bold=True,
        ).pack(anchor="w", pady=6)

    def claim_reward(self):
        flag = "decoy_reward_day"
        if self.game.state.flags.get(flag) == self.game.state.day:
            self.reward_status.configure(text="Hadiah hari ini sudah diambil.", fg=COLORS["muted"])
            return
        self.game.state.flags[flag] = self.game.state.day
        self.game.add_progress(coins_gain=50)
        try:
            self.game.save()
        except AmaraBaseError:
            self.reward_status.configure(text="Hadiah diterima, tetapi progres gagal disimpan.", fg=COLORS["orange"])
            return
        self.reward_status.configure(text="Hadiah diterima: +50 koin.", fg=COLORS["green_dark"])
