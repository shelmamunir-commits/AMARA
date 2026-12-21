import webbrowser
from typing import Any, Dict, List

import pygame

from content.game_content import (
    CHRONOLOGY_LIMIT,
    DECOY_ENTRIES,
    SURVEY_CONDITION_LABEL,
    SURVEY_FIELD_LABEL,
    SURVEY_FIELD_PLACEHOLDER,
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
from models.emergency_report import SilentEmergencyAlert, StandardAnonymousReport
from models.support_partner import LocationCoordinate
from township import art
from township.theme import (
    COLORS,
    HEIGHT,
    WIDTH,
    draw_icon,
    ellipsize,
    get_font,
    panel,
    text,
    text_width,
    wrap_text,
)

# Label diegetik tampil di UI; code tetap kode kategori asli di vault.
SURVEY_CHOICES = [(item["label"], item["code"]) for item in SURVEY_TYPES]

TABS = [
    ("catatan", "Survei", "clipboard"),
    ("tersimpan", "Arsip", "lock"),
    ("layanan", "Layanan", "heart"),
    ("mercusuar", "Mercusuar", "sun"),
    ("tenang", "Tenang", "moon"),
    ("privasi", "Privasi", "gear"),
]


def draw_lines(surface: pygame.Surface, lines: List[str], x: int, y: int, size: int, color, line_gap: int = 4, bold: bool = False) -> int:
    for line in lines:
        text(surface, line, (x, y), size, color, bold=bold)
        y += get_font(size, bold).get_linesize() + line_gap
    return y


def wrap_value(value: str, size: int, max_width: int, bold: bool = False) -> List[str]:
    lines: List[str] = []
    for paragraph in value.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        lines.extend(wrap_text(paragraph, size, max_width, bold))
    return lines


class JournalLock:
    def __init__(self, app: Any, controller: Any) -> None:
        self.app = app
        self.controller = controller
        self.pin = ""
        self.error = ""

    def reset(self) -> None:
        self.pin = ""
        self.error = ""

    def handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_RETURN:
            self.submit()
            return
        if event.key == pygame.K_BACKSPACE:
            self.pin = self.pin[:-1]
            return
        if event.unicode.isdigit() and len(self.pin) < 6:
            self.pin += event.unicode

    def submit(self) -> None:
        if len(self.pin) != 6:
            self.error = "Kunci terdiri dari 6 angka."
            return
        try:
            status = self.controller.process_pin_entry(self.pin)
        except AuthenticationLockoutError:
            self.error = "Buku ini terkunci sementara. Coba lagi nanti."
            self.pin = ""
            return
        except AmaraBaseError as error:
            self.error = str(error)
            self.pin = ""
            return
        if status == "PRIMARY_ACCESS":
            self.app.enter_safe_room()
        elif status == "DURESS_TRIGGERED":
            self.app.enter_decoy()
        else:
            self.error = "Kunci tidak cocok. Coba lagi."
            self.pin = ""

    def render(self) -> None:
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((18, 14, 10, 170))
        self.app.screen.blit(shade, (0, 0))
        rect = pygame.Rect(WIDTH // 2 - 250, 62, 500, 596)
        panel(self.app.screen, rect, COLORS["paper"], radius=24, border=2, border_color=COLORS["paper_dark"])
        pygame.draw.rect(
            self.app.screen,
            COLORS["wood_dark"],
            pygame.Rect(rect.x, rect.y, rect.w, 70),
            border_top_left_radius=24,
            border_top_right_radius=24,
        )
        draw_icon(self.app.screen, "lock", (rect.x + 34, rect.y + 35), 26, COLORS["gold_light"])
        text(self.app.screen, "BUKU HARIAN", (rect.x + 58, rect.y + 35), 26, COLORS["cream"], bold=True, anchor="midleft")
        draw_icon(self.app.screen, "lock", (rect.centerx, rect.y + 118), 52, COLORS["wood_dark"])
        text(self.app.screen, "Masukkan kunci 6 angka", (rect.centerx, rect.y + 168), 22, COLORS["ink"], bold=True, anchor="center")
        text(self.app.screen, "Catatan pribadi.", (rect.centerx, rect.y + 196), 16, COLORS["ink_soft"], anchor="center")
        slot_size = 48
        gap = 10
        start_x = rect.centerx - (slot_size * 6 + gap * 5) // 2
        for index in range(6):
            slot = pygame.Rect(start_x + index * (slot_size + gap), rect.y + 218, slot_size, 54)
            panel(self.app.screen, slot, COLORS["cream"], radius=10, shadow=False, border=2, border_color=COLORS["shadow_soft"])
            if index < len(self.pin):
                pygame.draw.circle(self.app.screen, COLORS["gold_dark"], slot.center, 8)
                pygame.draw.circle(self.app.screen, COLORS["gold_light"], (slot.centerx - 2, slot.centery - 2), 4)
        keypad_top = rect.y + 294
        key_w = 88
        key_h = 46
        key_gap = 12
        keypad_x = rect.centerx - (key_w * 3 + key_gap * 2) // 2
        digits = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "hapus", "0", "buka"]
        for index, label in enumerate(digits):
            col = index % 3
            row = index // 3
            key_rect = pygame.Rect(keypad_x + col * (key_w + key_gap), keypad_top + row * (key_h + 10), key_w, key_h)
            if label == "hapus":
                self.app.ui_button(key_rect, "HAPUS", self.backspace, COLORS["cream_dark"], size=17)
            elif label == "buka":
                self.app.ui_button(key_rect, "BUKA", self.submit, COLORS["green"], icon="arrow", size=17)
            else:
                self.app.ui_button(key_rect, label, lambda digit=label: self.press(digit), COLORS["paper_dark"], size=22)
        if self.error:
            text(self.app.screen, self.error, (rect.centerx, rect.y + 534), 16, COLORS["red_dark"], bold=True, anchor="center")
        self.app.ui_button(pygame.Rect(rect.centerx - 80, rect.bottom - 42, 160, 34), "Batal", self.app.cancel_journal, COLORS["wood_dark"], size=17)

    def press(self, digit: str) -> None:
        if len(self.pin) < 6:
            self.pin += digit
            self.error = ""

    def backspace(self) -> None:
        self.pin = self.pin[:-1]
        self.error = ""


class SafeRoom:
    def __init__(self, app: Any, controller: Any, game: Any) -> None:
        self.app = app
        self.controller = controller
        self.game = game
        self.tab = "catatan"
        self.selected_types = set()
        self.chronology = ""
        self.urgency = SURVEY_URGENCY[1]["value"]
        self.focus_field = False
        self.status = ""
        self.status_color = COLORS["green_dark"]
        self.saved_reports: List[Dict[str, Any]] = []
        self.report_page = 0
        self.breathing = False
        self.breath_start = 0.0
        self.wipe_armed = False

    def on_open(self) -> None:
        self.tab = "catatan"
        self.focus_field = False
        self.status = ""
        self.status_color = COLORS["green_dark"]
        self.breathing = False
        self.wipe_armed = False
        self.refresh_saved()

    def on_close(self) -> None:
        self.focus_field = False
        self.breathing = False
        self.wipe_armed = False

    def blur(self) -> None:
        self.focus_field = False

    def set_tab(self, tab: str) -> None:
        self.tab = tab
        self.focus_field = False
        self.wipe_armed = False
        self.status = ""
        self.status_color = COLORS["green_dark"]
        if tab == "tersimpan":
            self.refresh_saved()

    def refresh_saved(self) -> None:
        try:
            records = self.controller.read_report_type("STANDARD_ANONYMOUS")
            self.saved_reports = list(reversed(records))
            self.report_page = min(self.report_page, max(0, (len(self.saved_reports) - 1) // 3))
        except AmaraBaseError:
            self.saved_reports = []
            self.report_page = 0

    def handle_key(self, event: pygame.event.Event) -> None:
        if self.tab != "catatan" or not self.focus_field:
            if event.key == pygame.K_RETURN:
                self.focus_field = True
            return
        if event.key == pygame.K_BACKSPACE:
            self.chronology = self.chronology[:-1]
            return
        if event.key == pygame.K_RETURN:
            if len(self.chronology) < CHRONOLOGY_LIMIT:
                self.chronology += "\n"
            return
        if event.key == pygame.K_TAB:
            self.focus_field = False
            return
        if event.unicode and event.unicode.isprintable() and len(self.chronology) < CHRONOLOGY_LIMIT:
            self.chronology += event.unicode

    def render(self) -> None:
        self.app.hitbox(pygame.Rect(0, 0, WIDTH, HEIGHT), self.blur)
        self.draw_background()
        self.draw_header()
        self.draw_nav()
        content = pygame.Rect(252, 126, 1004, 576)
        panel(self.app.screen, content, COLORS["paper"], radius=20, border=1, border_color=COLORS["paper_dark"])
        if self.tab == "catatan":
            self.draw_notes_tab(content)
        elif self.tab == "tersimpan":
            self.draw_saved_tab(content)
        elif self.tab == "layanan":
            self.draw_services_tab(content)
        elif self.tab == "mercusuar":
            self.draw_sos_tab(content)
        elif self.tab == "tenang":
            self.draw_calm_tab(content)
        else:
            self.draw_privacy_tab(content)

    def draw_background(self) -> None:
        top = (249, 240, 220)
        bottom = (235, 221, 197)
        for y in range(0, HEIGHT, 6):
            color = art.mix_color(top, bottom, y / HEIGHT)
            pygame.draw.rect(self.app.screen, color, (0, y, WIDTH, 6))
        pygame.draw.circle(self.app.screen, (228, 211, 181), (1180, 120), 170)
        pygame.draw.circle(self.app.screen, (241, 227, 202), (90, 660), 190)

    def draw_header(self) -> None:
        header = pygame.Rect(0, 0, WIDTH, 78)
        pygame.draw.rect(self.app.screen, COLORS["green_dark"], header)
        pygame.draw.circle(self.app.screen, COLORS["gold"], (44, 38), 21)
        draw_icon(self.app.screen, "lock", (44, 38), 22, COLORS["green_dark"])
        text(self.app.screen, "Ruang Amara", (78, 10), 30, COLORS["cream"], bold=True)
        text(self.app.screen, "Ruang aman. Kamu bisa berhenti, melewati, atau keluar kapan saja.", (78, 48), 17, COLORS["gold_light"])
        self.app.ui_button(pygame.Rect(WIDTH - 226, 18, 202, 42), "KELUAR CEPAT", self.app.close_private, COLORS["red_dark"], icon="close", size=16)
        warning = pygame.Rect(24, 84, WIDTH - 48, 34)
        panel(self.app.screen, warning, COLORS["gold_light"], radius=10, shadow=False, border=1, border_color=COLORS["gold_dark"])
        text(self.app.screen, "Peringatan: ruang ini berisi catatan sensitif. Kamu dapat berhenti kapan saja.", (warning.x + 14, warning.centery), 16, COLORS["ink"], bold=True, anchor="midleft")

    def draw_nav(self) -> None:
        nav = pygame.Rect(24, 126, 214, 576)
        panel(self.app.screen, nav, COLORS["paper"], radius=18, border=1, border_color=COLORS["paper_dark"])
        text(self.app.screen, "NAVIGASI", (nav.x + 18, nav.y + 12), 15, COLORS["ink_soft"], bold=True)
        y = nav.y + 42
        for key, label, icon in TABS:
            active = key == self.tab
            color = COLORS["green"] if active else COLORS["paper_dark"]
            text_color = COLORS["white"] if active else COLORS["ink_soft"]
            self.app.ui_button(
                pygame.Rect(nav.x + 12, y, nav.w - 24, 46),
                label,
                lambda name=key: self.set_tab(name),
                color,
                icon=icon,
                size=17,
            )
            y += 52
        status_rect = pygame.Rect(nav.x + 12, nav.bottom - 208, nav.w - 24, 196)
        panel(self.app.screen, status_rect, COLORS["cream"], radius=12, shadow=False)
        text(self.app.screen, "STATUS", (status_rect.x + 12, status_rect.y + 10), 15, COLORS["gold_dark"], bold=True)
        if self.status:
            lines = wrap_value(self.status, 15, status_rect.w - 24, True)
            draw_lines(self.app.screen, lines[:7], status_rect.x + 12, status_rect.y + 34, 15, self.status_color, line_gap=1, bold=True)
        else:
            lines = wrap_text("Data sensitif tetap lokal dan terenkripsi.", 15, status_rect.w - 24)
            draw_lines(self.app.screen, lines, status_rect.x + 12, status_rect.y + 34, 15, COLORS["ink_soft"], line_gap=2)
        text(self.app.screen, "Esc: keluar cepat", (status_rect.x + 12, status_rect.bottom - 24), 14, COLORS["ink_soft"])

    def content_header(self, content: pygame.Rect, title: str, subtitle: str) -> None:
        text(self.app.screen, title, (content.x + 26, content.y + 12), 28, COLORS["ink"], bold=True)
        text(self.app.screen, subtitle, (content.x + 26, content.y + 50), 17, COLORS["ink_soft"])
        pygame.draw.line(self.app.screen, COLORS["paper_dark"], (content.x + 26, content.y + 78), (content.right - 26, content.y + 78), 2)

    def draw_notes_tab(self, content: pygame.Rect) -> None:
        self.content_header(content, SURVEY_TITLE, SURVEY_PROMPT)
        text(self.app.screen, SURVEY_CONDITION_LABEL, (content.x + 26, content.y + 98), 18, COLORS["ink"], bold=True)
        chip_width = (content.w - 52 - 32) // 3
        for index, (label, code) in enumerate(SURVEY_CHOICES):
            col = index % 3
            row = index // 3
            rect = pygame.Rect(content.x + 26 + col * (chip_width + 16), content.y + 124 + row * 44, chip_width, 40)
            active = code in self.selected_types
            color = COLORS["green"] if active else COLORS["paper_dark"]
            self.app.ui_button(rect, label, lambda name=code: self.toggle_type(name), color, icon="check" if active else None, size=16)
        text(self.app.screen, SURVEY_URGENCY_PROMPT, (content.x + 26, content.y + 214), 17, COLORS["ink"], bold=True)
        urgency_width = (content.w - 52 - 30) // 4
        for index, option in enumerate(SURVEY_URGENCY):
            rect = pygame.Rect(content.x + 26 + index * (urgency_width + 10), content.y + 238, urgency_width, 34)
            active = self.urgency == option["value"]
            color = COLORS["teal"] if active else COLORS["paper_dark"]
            self.app.ui_button(
                rect,
                option["label"],
                lambda value=option["value"]: self.set_urgency(value),
                color,
                icon="clock" if active else None,
                size=14,
            )
        text(self.app.screen, SURVEY_FIELD_LABEL, (content.x + 26, content.y + 280), 17, COLORS["ink"], bold=True)
        field = pygame.Rect(content.x + 26, content.y + 304, content.w - 52, 126)
        border = COLORS["gold_dark"] if self.focus_field else COLORS["shadow_soft"]
        panel(self.app.screen, field, COLORS["white"], radius=12, shadow=False, border=2, border_color=border)
        self.app.hitbox(field, self.focus_input)
        self.draw_chronology(field)
        text(self.app.screen, "{}/{}".format(len(self.chronology), CHRONOLOGY_LIMIT), (field.right - 12, field.bottom - 8), 14, COLORS["ink_soft"], anchor="bottomright")
        self.app.ui_button(pygame.Rect(content.x + 26, content.y + 440, 240, 46), "SIMPAN CATATAN", self.submit_report, COLORS["green"], icon="check", size=17)
        self.app.ui_button(pygame.Rect(content.x + 278, content.y + 440, 160, 46), "Bersihkan", self.clear_report, COLORS["cream_dark"], size=17)
        self.app.ui_button(pygame.Rect(content.x + 450, content.y + 440, 200, 46), "Lihat Arsip", lambda: self.set_tab("tersimpan"), COLORS["gold_dark"], size=17)
        if self.status:
            lines = wrap_value(self.status, 17, content.w - 52, True)
            draw_lines(self.app.screen, lines[:2], content.x + 26, content.y + 500, 17, self.status_color, line_gap=3, bold=True)

    def draw_chronology(self, field: pygame.Rect) -> None:
        size = 19
        step = get_font(size).get_linesize() + 2
        origin = (field.x + 14, field.y + 10)
        if not self.chronology:
            text(self.app.screen, SURVEY_FIELD_PLACEHOLDER, origin, size, COLORS["shadow_soft"])
            shown, lines = [""], [""]
        else:
            lines = wrap_value(self.chronology, size, field.w - 30)
            visible = max(1, (field.h - 34) // step)
            shown = lines[-visible:]
            if len(lines) > visible:
                shown = ["..."] + shown[1:]
            draw_lines(self.app.screen, shown, origin[0], origin[1], size, COLORS["ink"], line_gap=2)
        if self.focus_field and int(self.app.time * 2) % 2 == 0:
            cursor_x = origin[0] + (text_width(shown[-1], size) + 1 if self.chronology else 0)
            cursor_y = origin[1] + step * (len(shown) - 1)
            pygame.draw.line(self.app.screen, COLORS["gold_dark"], (cursor_x, cursor_y), (cursor_x, cursor_y + size), 2)

    def toggle_type(self, name: str) -> None:
        if name in self.selected_types:
            self.selected_types.remove(name)
        else:
            self.selected_types.add(name)
        self.status = ""
        self.focus_field = False

    def set_urgency(self, value: str) -> None:
        self.urgency = value
        self.status = ""
        self.focus_field = False

    def focus_input(self) -> None:
        self.focus_field = True

    def clear_report(self) -> None:
        self.selected_types.clear()
        self.chronology = ""
        self.urgency = SURVEY_URGENCY[1]["value"]
        self.status = ""
        self.focus_field = False

    def submit_report(self) -> None:
        categories = sorted({canonical_code(name) for name in self.selected_types})
        if not categories:
            self.status = "Pilih minimal satu kondisi yang diamati."
            self.status_color = COLORS["red_dark"]
            return
        if len(self.chronology.strip()) < 10:
            self.status = "Catatan kondisi minimal 10 karakter."
            self.status_color = COLORS["red_dark"]
            return
        try:
            chronology = append_urgency_note(self.chronology.strip(), self.urgency, CHRONOLOGY_LIMIT)
            report = StandardAnonymousReport(violence_types=categories, chronology=chronology)
            payload = self.controller.submit_report(report)
            total = len(self.controller.read_report_type("STANDARD_ANONYMOUS"))
            self.status = "Tersimpan lokal & terenkripsi (SIMULASI). ID: {} | Total catatan: {}.".format(payload["report_id"], total)
            self.status_color = COLORS["green_dark"]
            self.selected_types.clear()
            self.chronology = ""
            self.focus_field = False
            self.refresh_saved()
            self.app.spawn_burst(WIDTH - 120, 640, COLORS["gold_light"], 14)
        except AmaraBaseError as error:
            self.status = str(error)
            self.status_color = COLORS["red_dark"]

    def draw_saved_tab(self, content: pygame.Rect) -> None:
        self.content_header(content, "Arsip Catatan", "Semua catatan dibaca dari vault lokal yang terenkripsi.")
        count = len(self.saved_reports)
        text(self.app.screen, "{} catatan".format(count), (content.x + 26, content.y + 90), 18, COLORS["ink_soft"], bold=True)
        self.app.ui_button(pygame.Rect(content.right - 166, content.y + 84, 140, 38), "Muat Ulang", self.refresh_saved, COLORS["teal_dark"], size=16)
        if not self.saved_reports:
            empty = pygame.Rect(content.x + 26, content.y + 132, content.w - 52, 110)
            panel(self.app.screen, empty, COLORS["cream"], radius=14, shadow=False)
            draw_icon(self.app.screen, "clipboard", (empty.x + 36, empty.centery), 30, COLORS["shadow_soft"])
            text(self.app.screen, "Belum ada catatan tersimpan.", (empty.x + 66, empty.centery - 24), 20, COLORS["ink"], bold=True)
            text(self.app.screen, "Catatan yang kamu simpan akan muncul di sini.", (empty.x + 66, empty.centery + 8), 16, COLORS["ink_soft"])
            return
        start = content.y + 130
        page_records = self.saved_reports[self.report_page * 3:(self.report_page + 1) * 3]
        for index, record in enumerate(page_records):
            card = pygame.Rect(content.x + 26, start + index * 124, content.w - 52, 116)
            panel(self.app.screen, card, COLORS["cream"], radius=12, shadow=False)
            draw_icon(self.app.screen, "clipboard", (card.x + 26, card.y + 28), 24, COLORS["wood_dark"])
            text(self.app.screen, str(record.get("timestamp", "")), (card.x + 48, card.y + 8), 17, COLORS["ink"], bold=True)
            text(self.app.screen, str(record.get("report_id", "")), (card.right - 16, card.y + 10), 14, COLORS["gold_dark"], bold=True, anchor="topright")
            categories = ", ".join(survey_label(str(item)) for item in record.get("violence_types", []))
            text(self.app.screen, ellipsize(categories, 16, card.w - 72, True), (card.x + 48, card.y + 34), 16, COLORS["red_dark"], bold=True)
            chronology = wrap_value(str(record.get("chronology", "")), 17, card.w - 72)
            if len(chronology) > 2:
                chronology = [chronology[0], ellipsize(chronology[1] + " …", 17, card.w - 72)]
            draw_lines(self.app.screen, chronology, card.x + 48, card.y + 60, 17, COLORS["ink_soft"], line_gap=1)
        page_count = max(1, (len(self.saved_reports) + 2) // 3)
        self.app.ui_button(pygame.Rect(content.x + 26, content.bottom - 52, 140, 40), "Sebelumnya", lambda: self.change_page(-1), COLORS["cream_dark"], size=16, disabled=self.report_page <= 0)
        text(self.app.screen, "Halaman {} / {}".format(self.report_page + 1, page_count), (content.centerx, content.bottom - 32), 17, COLORS["ink_soft"], bold=True, anchor="center")
        self.app.ui_button(pygame.Rect(content.right - 166, content.bottom - 52, 140, 40), "Berikutnya", lambda: self.change_page(1), COLORS["cream_dark"], size=16, disabled=self.report_page >= page_count - 1)

    def change_page(self, direction: int) -> None:
        page_count = max(1, (len(self.saved_reports) + 2) // 3)
        self.report_page = max(0, min(page_count - 1, self.report_page + direction))

    
    def draw_services_tab(self, content: pygame.Rect) -> None:
        text(
            self.app.screen,
            "Layanan",
            (content.x + 26, content.y + 24),
            28,
            COLORS["ink"],
            bold=True
        )
        pygame.draw.line(
            self.app.screen,
            COLORS["paper_dark"],
            (content.x + 26, content.y + 66),
            (content.right - 26, content.y + 66),
            2
        )

        text(
            self.app.screen,
            "Bahaya langsung? Cari tempat aman, hubungi 112 atau 110. Pengaduan: SAPA 129.",
            (content.x + 26, content.y + 84),
            17,
            COLORS["red_dark"],
            bold=True
        )
        partners = self.controller.get_all_partners()

        y = content.y + 112
        for partner in partners[:6]:
            card = pygame.Rect(content.x + 26, y, content.w - 52, 72)
            panel(self.app.screen, card, COLORS["cream"], radius=12, shadow=False)
            draw_icon(self.app.screen, "heart", (card.x + 28, card.centery), 24, COLORS["red"])
            text(self.app.screen, partner.name, (card.x + 50, card.y + 4), 19, COLORS["ink"], bold=True)
            hours = "24 jam" if partner.is_24_hours else "jam kerja"
            text(self.app.screen, "{}  •  {}".format(partner.category, hours), (card.x + 50, card.y + 29), 15, COLORS["ink_soft"])
            if partner.notes:
                text(self.app.screen, ellipsize(partner.notes, 14, card.w - 430), (card.x + 50, card.y + 50), 14, COLORS["ink_soft"])
            text(self.app.screen, partner.contact, (card.right - 364, card.centery - 9), 17, COLORS["gold_dark"], bold=True, anchor="midleft")
            self.app.ui_button(
                pygame.Rect(card.right - 216, card.y + 18, 96, 36),
                "TELEPON",
                lambda number=partner.contact: self.open_phone(number),
                COLORS["green"],
                size=15,
            )
            wa_link = partner.get_whatsapp_link()
            self.app.ui_button(
                pygame.Rect(card.right - 112, card.y + 18, 102, 36),
                "WHATSAPP",
                lambda link=wa_link: self.open_url(link),
                (37, 160, 85),
                size=14,
                disabled=not wa_link,
            )
            y += 76

    def open_phone(self, number: str) -> None:
        digits = "".join(character for character in number if character.isdigit() or character == "+")
        self.status = "Membuka panggilan ke {}.".format(number)
        self.status_color = COLORS["ink_soft"]
        webbrowser.open("tel:{}".format(digits))

    def open_url(self, url: str) -> None:
        if not url:
            return
        self.status = "Membuka tautan layanan."
        self.status_color = COLORS["ink_soft"]
        webbrowser.open(url)

    def draw_sos_tab(self, content: pygame.Rect) -> None:
        self.content_header(content, "Mercusuar Darurat", "Simulasi sinyal senyap. Tidak ada sinyal nyata yang dikirim.")
        badge = pygame.Rect(content.x + 26, content.y + 86, 112, 30)
        panel(self.app.screen, badge, COLORS["red"], radius=8, shadow=False)
        text(self.app.screen, "SIMULASI", badge.center, 15, COLORS["cream"], bold=True, anchor="center")
        illustration = pygame.Rect(content.x + 26, content.y + 128, 360, 270)
        panel(self.app.screen, illustration, COLORS["cream"], radius=16, shadow=False)
        self.draw_lighthouse(illustration)
        right_x = content.x + 410
        lines = wrap_text(
            "Fitur ini menyimpan simulasi sinyal darurat secara lokal. Di versi produksi, sinyal hanya dikirim setelah konfigurasi dan konfirmasi.",
            18,
            560,
        )
        draw_lines(self.app.screen, lines, right_x, content.y + 92, 18, COLORS["ink"], line_gap=4)
        text(self.app.screen, "Arahkan sinyal ke orang yang kamu percaya.", (right_x, content.y + 202), 17, COLORS["ink_soft"], bold=True)
        self.app.ui_button(pygame.Rect(right_x, content.y + 234, 360, 52), "Simulasikan Sinyal Darurat", self.simulate_sos, COLORS["red"], icon="sun", size=18)
        if self.status:
            lines = wrap_value(self.status, 16, 560, True)
            draw_lines(self.app.screen, lines[:3], right_x, content.y + 302, 16, self.status_color, line_gap=2, bold=True)
        text(self.app.screen, "Butuh bantuan sekarang?", (right_x, content.y + 390), 18, COLORS["ink"], bold=True)
        self.app.ui_button(pygame.Rect(right_x, content.y + 424, 140, 46), "Telepon 112", lambda: self.open_phone("112"), COLORS["red"], size=17)
        self.app.ui_button(pygame.Rect(right_x + 154, content.y + 424, 140, 46), "Telepon 110", lambda: self.open_phone("110"), COLORS["red_dark"], size=17)
        self.app.ui_button(pygame.Rect(right_x + 308, content.y + 424, 180, 46), "WA SAPA 129", lambda: self.open_url("https://wa.me/628111129129"), (37, 160, 85), size=17)
        text(self.app.screen, "Mercusuar tidak menggantikan panggilan darurat.", (right_x, content.y + 484), 15, COLORS["ink_soft"], bold=True)

    def draw_lighthouse(self, rect: pygame.Rect) -> None:
        base_y = rect.bottom - 62
        pygame.draw.ellipse(self.app.screen, (78, 146, 120), (rect.x + 20, base_y, rect.w - 40, 34))
        pygame.draw.polygon(self.app.screen, COLORS["cream_dark"], [(rect.centerx - 34, base_y), (rect.centerx - 18, rect.y + 66), (rect.centerx + 18, rect.y + 66), (rect.centerx + 34, base_y)])
        for index in range(4):
            y = rect.y + 96 + index * 32
            pygame.draw.line(self.app.screen, COLORS["red"], (rect.centerx - 24, y), (rect.centerx + 24, y), 7)
        pygame.draw.rect(self.app.screen, COLORS["wood_dark"], (rect.centerx - 24, rect.y + 42, 48, 30), border_radius=4)
        pygame.draw.rect(self.app.screen, COLORS["gold_light"], (rect.centerx - 18, rect.y + 48, 36, 18), border_radius=3)
        pygame.draw.polygon(self.app.screen, COLORS["red"], [(rect.centerx - 30, rect.y + 42), (rect.centerx, rect.y + 16), (rect.centerx + 30, rect.y + 42)])
        beam = pygame.Surface((rect.w, 120), pygame.SRCALPHA)
        pygame.draw.polygon(beam, (255, 235, 150, 78), [(rect.centerx, 64), (rect.right - 14, 20), (rect.right - 14, 76)])
        self.app.screen.blit(beam, (rect.x, rect.y + 20))
        art.glow(self.app.screen, rect.centerx, rect.y + 56, 32, COLORS["gold_light"], 55)
        pygame.draw.circle(self.app.screen, COLORS["gold"], (rect.centerx, rect.y + 56), 8)
        text(self.app.screen, "Tahan sinyal, bukan rahasia.", (rect.centerx, rect.bottom - 18), 16, COLORS["ink_soft"], bold=True, anchor="center")

    def simulate_sos(self) -> None:
        try:
            alert = SilentEmergencyAlert(
                location=LocationCoordinate(latitude=-7.3112, longitude=112.7289),
                simulated=True,
            )
            payload = self.controller.submit_report(alert)
            self.status = "SIMULASI tersimpan lokal. Tidak ada sinyal yang dikirim. ID: {}.".format(payload["report_id"])
            self.status_color = COLORS["gold_dark"]
            self.app.spawn_burst(WIDTH - 160, 520, COLORS["gold_light"], 16)
        except AmaraBaseError as error:
            self.status = str(error)
            self.status_color = COLORS["red_dark"]

    def draw_calm_tab(self, content: pygame.Rect) -> None:
        self.content_header(content, "Taman Tenang", "Duduk dengan nyaman. Ikuti lingkaran. Kamu bisa berhenti kapan saja.")
        center = (content.centerx, content.y + 260)
        if not self.breathing:
            radius = 72.0
            label = "Siap saat kamu siap."
            color = COLORS["green"]
        else:
            cycle = (self.app.time - self.breath_start) % 12.0
            if cycle < 4.0:
                ratio = cycle / 4.0
                label = "Tarik napas perlahan..."
                color = COLORS["teal"]
            elif cycle < 6.0:
                ratio = 1.0
                label = "Tahan sebentar..."
                color = COLORS["gold"]
            elif cycle < 10.0:
                ratio = 1.0 - (cycle - 6.0) / 4.0
                label = "Buang napas perlahan..."
                color = COLORS["green"]
            else:
                ratio = 0.0
                label = "Istirahat sejenak..."
                color = COLORS["teal_dark"]
            radius = 70.0 + 58.0 * ratio
        art.glow(self.app.screen, center[0], center[1], int(radius + 42), color, 38)
        pygame.draw.circle(self.app.screen, COLORS["cream"], center, int(radius + 28))
        pygame.draw.circle(self.app.screen, color, center, int(radius))
        pygame.draw.circle(self.app.screen, COLORS["white"], center, max(8, int(radius * 0.26)))
        text(self.app.screen, label, (center[0], center[1] + int(radius) + 38), 24, COLORS["green_dark"], bold=True, anchor="center")
        text(self.app.screen, "Empat detik tarik, dua detik tahan, empat detik buang.", (center[0], center[1] + int(radius) + 70), 16, COLORS["ink_soft"], anchor="center")
        self.app.ui_button(pygame.Rect(center[0] - 170, content.bottom - 66, 140, 46), "Berhenti" if self.breathing else "Mulai", self.toggle_breathing, COLORS["green"], size=17)
        self.app.ui_button(pygame.Rect(center[0] - 14, content.bottom - 66, 200, 46), "Kembali ke Desa", self.app.close_private, COLORS["cream_dark"], size=17)

    def toggle_breathing(self) -> None:
        self.breathing = not self.breathing
        if self.breathing:
            self.breath_start = self.app.time
            self.status = "Latihan napas dimulai."
        else:
            self.status = "Latihan napas berhenti."

    def draw_privacy_tab(self, content: pygame.Rect) -> None:
        self.content_header(content, "AMARA (Aman, Anonim, Berani Bicara): catatan pribadi & layanan bantuan.", "")
        paragraphs = [
            "Data catatan dan sinyal simulasi disimpan secara lokal dan terenkripsi. Aplikasi ini tidak mengirim data ke server.",
            "Tidak ada jaminan anonimitas atau keselamatan penuh. Jika perangkat ini dipantau, gunakan perangkat lain yang lebih aman.",
            "Untuk bantuan nyata, hubungi 112, 110, atau hotline SAPA 129",
            "Keselamatan dahulu, jujur, kamu memegang kendali, tidak menghakimi, dan tidak menjadikan trauma sebagai permainan.",
        ]
        y = content.y + 90
        for paragraph in paragraphs:
            lines = wrap_text(paragraph, 17, content.w - 52)
            y = draw_lines(self.app.screen, lines, content.x + 26, y, 17, COLORS["ink_soft"], line_gap=2)
            y += 10
        danger = pygame.Rect(content.x + 26, content.bottom - 190, content.w - 52, 164)
        panel(self.app.screen, danger, (252, 232, 230), radius=14, shadow=False, border=1, border_color=(230, 176, 170))
        draw_icon(self.app.screen, "lock", (danger.x + 32, danger.y + 34), 28, COLORS["red_dark"])
        text(self.app.screen, "Hapus data sensitif", (danger.x + 58, danger.y + 14), 21, COLORS["red_dark"], bold=True)
        text(self.app.screen, "Menghapus semua catatan dan sinyal simulasi dari perangkat. Tidak dapat dibatalkan.", (danger.x + 58, danger.y + 46), 16, COLORS["ink_soft"])
        if self.wipe_armed:
            text(self.app.screen, "Konfirmasi terakhir: data akan dihapus permanen dari vault lokal.", (danger.x + 26, danger.y + 82), 16, COLORS["red_dark"], bold=True)
            self.app.ui_button(pygame.Rect(danger.x + 26, danger.bottom - 54, 300, 44), "KONFIRMASI HAPUS", self.confirm_wipe, COLORS["red_dark"], size=17)
            self.app.ui_button(pygame.Rect(danger.x + 340, danger.bottom - 54, 130, 44), "Batal", lambda: self.disarm_wipe(), COLORS["cream_dark"], size=17)
        else:
            self.app.ui_button(pygame.Rect(danger.x + 26, danger.bottom - 54, 300, 44), "Hapus Semua Data Sensitif", self.arm_wipe, COLORS["red"], size=17)
            self.app.ui_button(pygame.Rect(danger.right - 186, danger.bottom - 54, 160, 44), "Kunci Ruang", self.app.close_private, COLORS["wood_dark"], size=17)

    def arm_wipe(self) -> None:
        self.wipe_armed = True
        self.status = "Tekan konfirmasi untuk menghapus semua data sensitif."
        self.status_color = COLORS["red_dark"]

    def disarm_wipe(self) -> None:
        self.wipe_armed = False
        self.status = "Penghapusan dibatalkan."
        self.status_color = COLORS["ink_soft"]

    def confirm_wipe(self) -> None:
        try:
            self.controller.panic_wipe()
            self.wipe_armed = False
            self.saved_reports = []
            self.app.close_private("Semua data sensitif dihapus dari perangkat.")
        except AmaraBaseError as error:
            self.status = str(error)
            self.status_color = COLORS["red_dark"]

    def render_decoy(self) -> None:
        self.draw_background()
        header = pygame.Rect(0, 0, WIDTH, 78)
        pygame.draw.rect(self.app.screen, COLORS["wood_dark"], header)
        draw_icon(self.app.screen, "clipboard", (44, 38), 24, COLORS["gold_light"])
        text(self.app.screen, "Buku Harian", (78, 10), 30, COLORS["cream"], bold=True)
        text(self.app.screen, "Catatan harian.", (78, 48), 17, COLORS["gold_light"])
        self.app.ui_button(pygame.Rect(WIDTH - 224, 18, 200, 42), "Kembali ke Desa", self.app.close_private, COLORS["cream_dark"], size=17)
        card = pygame.Rect(54, 112, WIDTH - 108, 494)
        panel(self.app.screen, card, COLORS["paper"], radius=22, border=1, border_color=COLORS["paper_dark"])
        text(self.app.screen, "Catatan Harian", (card.x + 30, card.y + 22), 28, COLORS["ink"], bold=True)
        text(self.app.screen, "Hari ke-{}".format(self.game.day), (card.right - 30, card.y + 30), 17, COLORS["ink_soft"], anchor="topright")
        y = card.y + 80
        for entry in DECOY_ENTRIES:
            panel(self.app.screen, pygame.Rect(card.x + 30, y, card.w - 60, 66), COLORS["cream"], radius=10, shadow=False)
            pygame.draw.circle(self.app.screen, COLORS["gold_dark"], (card.x + 52, y + 22), 4)
            lines = wrap_text(entry, 19, card.w - 130)
            draw_lines(self.app.screen, lines[:2], card.x + 66, y + 10, 19, COLORS["ink"], line_gap=2)
            y += 78
        footer = pygame.Rect(card.x + 30, card.bottom - 88, card.w - 60, 58)
        panel(self.app.screen, footer, COLORS["cream_dark"], radius=12, shadow=False)
        text(self.app.screen, "Hadiah harian desa tersedia saat menjelajah desa.", (footer.x + 18, footer.centery), 17, COLORS["ink_soft"], bold=True, anchor="midleft")
