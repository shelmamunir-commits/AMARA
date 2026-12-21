import tkinter as tk
from tkinter import ttk

COLORS = {
    "ink": "#2B1B12",
    "ink_soft": "#5C3A24",
    "cream": "#FDF3E1",
    "cream_dark": "#F2E2C4",
    "paper": "#FFF9ED",
    "brown": "#4A2511",
    "brown_light": "#8C4A27",
    "gold": "#E7B84B",
    "gold_light": "#F6D98A",
    "green": "#4E9F3D",
    "green_dark": "#2F6B2A",
    "green_light": "#8BC34A",
    "blue": "#3C7DBF",
    "blue_dark": "#24507F",
    "red": "#C0392B",
    "red_dark": "#8E2A1F",
    "orange": "#D98324",
    "muted": "#8A6B52",
    "white": "#FFFFFF",
    "shadow": "#D8C3A5",
    "sky": "#9FD3E8",
    "water": "#5BB8D4",
    "water_dark": "#3A93AF",
    "soil": "#8A5A34",
    "soil_dark": "#6B4326",
    "roof_red": "#B04A3A",
    "roof_blue": "#3B6EA5",
    "roof_orange": "#C9792E",
    "wood": "#B98152",
}

FONT_FAMILY = "Poppins"

# Ukuran huruf dalam piksel (nilai negatif di Tk), supaya sama di Mac dan Windows.
PIXEL_SIZES = {8: 13, 9: 14, 10: 15, 11: 16, 12: 17, 13: 18, 14: 19, 15: 20, 16: 21, 17: 23, 18: 24, 20: 26, 21: 27, 22: 28}


def font(size: int = 12, bold: bool = False, italic: bool = False):
    size = -PIXEL_SIZES.get(size, size)
    style = []
    if bold:
        style.append("bold")
    if italic:
        style.append("italic")
    if style:
        return (FONT_FAMILY, size, " ".join(style))
    return (FONT_FAMILY, size)


class ThemedButton(tk.Label):
    def __init__(
        self,
        master,
        text,
        command=None,
        bg=None,
        fg=None,
        hover=None,
        font_size=12,
        bold=False,
        padx=14,
        pady=8,
        width=None,
        anchor="center",
    ):
        self._bg = bg or COLORS["green"]
        self._fg = fg or COLORS["ink"]
        self._hover = hover or COLORS["green_dark"]
        self._command = command
        self._enabled = True
        options = {
            "text": text,
            "bg": self._bg,
            "fg": self._fg,
            "font": font(font_size, bold),
            "padx": padx,
            "pady": pady,
            "cursor": "hand2",
            "anchor": anchor,
        }
        if width is not None:
            options["width"] = width
        super().__init__(master, **options)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_click(self, event):
        if self._enabled and self._command:
            self._command()

    def _on_enter(self, event):
        if self._enabled:
            self.configure(bg=self._hover)

    def _on_leave(self, event):
        if self._enabled:
            self.configure(bg=self._bg)

    def set_colors(self, bg: str, fg: str, hover: str = None):
        self._bg = bg
        self._fg = fg
        if hover:
            self._hover = hover
        self.configure(bg=bg, fg=fg)

    def set_text(self, text: str):
        self.configure(text=text)

    def set_enabled(self, enabled: bool):
        self._enabled = enabled
        self.configure(
            cursor="hand2" if enabled else "arrow",
            fg=self._fg if enabled else COLORS["muted"],
        )


class Card(tk.Frame):
    def __init__(self, master, bg=None, border=None, padx=0, pady=0):
        super().__init__(
            master,
            bg=bg or COLORS["paper"],
            highlightbackground=border or COLORS["shadow"],
            highlightthickness=1,
            bd=0,
            padx=padx,
            pady=pady,
        )


class ScrollFrame(tk.Frame):
    def __init__(self, master, bg=None):
        super().__init__(master, bg=bg or COLORS["cream"])
        self._bg = bg or COLORS["cream"]
        self.canvas = tk.Canvas(self, bg=self._bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=self._bg)
        self._window = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.body.bind("<Configure>", self._on_body_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        # Pasang saat kursor berada di area ini, agar scroll jalan di atas teks dan kartu juga.
        self.bind("<Enter>", self._bind_wheel)
        self.bind("<Leave>", self._unbind_wheel)
        self.bind("<Destroy>", self._unbind_wheel)

    def _bind_wheel(self, event=None):
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(sequence, self._on_mousewheel)

    def _unbind_wheel(self, event=None):
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.unbind_all(sequence)

    def _on_body_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_mousewheel(self, event):
        if self.canvas.yview() == (0.0, 1.0):
            return
        up = event.num == 4 or event.delta > 0
        self.canvas.yview_scroll(-2 if up else 2, "units")


class TabView(tk.Frame):
    def __init__(self, master, tabs, bg=None, active_bg=None, idle_bg=None):
        super().__init__(master, bg=bg or COLORS["cream"])
        self._bg = bg or COLORS["cream"]
        self._active_bg = active_bg or COLORS["green"]
        self._idle_bg = idle_bg or COLORS["cream_dark"]
        self._frames = {}
        self._buttons = {}
        self._active = None
        self.bar = tk.Frame(self, bg=self._bg)
        self.bar.pack(fill="x", pady=(0, 6))
        self.content = tk.Frame(self, bg=self._bg)
        self.content.pack(fill="both", expand=True)
        for key, label in tabs:
            button = ThemedButton(
                self.bar,
                label,
                command=lambda tab_key=key: self.show(tab_key),
                bg=self._idle_bg,
                fg=COLORS["ink"],
                hover=COLORS["gold_light"],
                font_size=11,
                bold=True,
                padx=12,
                pady=7,
            )
            button.pack(side="left", padx=3, pady=2)
            self._buttons[key] = button
        if tabs:
            self.show(tabs[0][0])

    def add_tab(self, key: str, frame: tk.Frame) -> None:
        self._frames[key] = frame
        frame.configure(bg=self._bg)
        if self._active is None or key == self._active:
            self.show(key)

    def show(self, key: str) -> None:
        if key not in self._frames:
            self._active = key
            return
        for frame_key, frame in self._frames.items():
            if frame_key == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        for button_key, button in self._buttons.items():
            if button_key == key:
                button.set_colors(self._active_bg, COLORS["white"], COLORS["green_dark"])
            else:
                button.set_colors(self._idle_bg, COLORS["ink"], COLORS["gold_light"])
        self._active = key


def center_window(window: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    parent.update_idletasks()
    root_x = parent.winfo_rootx()
    root_y = parent.winfo_rooty()
    root_w = parent.winfo_width()
    root_h = parent.winfo_height()
    x = root_x + max(0, (root_w - width) // 2)
    y = root_y + max(0, (root_h - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")
