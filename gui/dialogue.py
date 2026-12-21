import tkinter as tk

from gui.theme import COLORS, ThemedButton, font


class DialogueBox(tk.Frame):
    def __init__(self, master, on_close):
        super().__init__(
            master,
            bg=COLORS["paper"],
            highlightbackground=COLORS["brown_light"],
            highlightthickness=3,
            bd=0,
        )
        self.on_close = on_close
        self.npc = None
        self.lines = []
        self.choices = []
        self.choice_handler = None
        self.index = 0

        self.portrait = tk.Canvas(self, width=86, height=86, bg=COLORS["cream_dark"], highlightthickness=0)
        self.portrait.pack(side="left", padx=(16, 10), pady=16)

        right = tk.Frame(self, bg=COLORS["paper"])
        right.pack(side="left", fill="both", expand=True, padx=(0, 16), pady=12)

        header = tk.Frame(right, bg=COLORS["paper"])
        header.pack(fill="x")
        self.name_label = tk.Label(header, text="", bg=COLORS["paper"], fg=COLORS["brown"], font=font(14, True))
        self.name_label.pack(side="left")
        self.role_label = tk.Label(header, text="", bg=COLORS["paper"], fg=COLORS["muted"], font=font(10, italic=True))
        self.role_label.pack(side="left", padx=10)

        self.text_label = tk.Label(
            right,
            text="",
            bg=COLORS["paper"],
            fg=COLORS["ink"],
            font=font(12),
            justify="left",
            anchor="w",
            wraplength=760,
        )
        self.text_label.pack(fill="x", pady=(6, 8))

        self.buttons = tk.Frame(right, bg=COLORS["paper"])
        self.buttons.pack(fill="x")

    def show(self, npc: dict, lines: list, choices: list, choice_handler) -> None:
        self.npc = npc
        self.lines = list(lines)
        self.choices = list(choices)
        self.choice_handler = choice_handler
        self.index = 0
        self.name_label.configure(text=npc.get("name", "Warga"))
        self.role_label.configure(text=npc.get("role", ""))
        self._draw_portrait(npc)
        self._render_line()

    def _draw_portrait(self, npc: dict) -> None:
        self.portrait.delete("all")
        shirt = npc.get("shirt", COLORS["green"])
        hair = npc.get("hair", COLORS["brown"])
        skin = npc.get("skin", "#F2C9A0")
        self.portrait.create_oval(4, 4, 82, 82, fill=COLORS["cream"], outline=COLORS["shadow"], width=2)
        self.portrait.create_oval(20, 54, 66, 90, fill=shirt, outline=COLORS["ink"], width=2)
        self.portrait.create_oval(26, 18, 60, 58, fill=skin, outline=COLORS["ink"], width=2)
        self.portrait.create_arc(24, 10, 62, 42, start=0, extent=180, fill=hair, outline=hair)
        self.portrait.create_oval(34, 36, 37, 39, fill=COLORS["ink"], outline="")
        self.portrait.create_oval(49, 36, 52, 39, fill=COLORS["ink"], outline="")
        self.portrait.create_line(37, 47, 49, 47, fill=COLORS["ink"], width=2)

    def _clear_buttons(self) -> None:
        for widget in self.buttons.winfo_children():
            widget.destroy()

    def _render_line(self) -> None:
        self._clear_buttons()
        self.text_label.configure(text=self.lines[self.index])
        if self.index < len(self.lines) - 1:
            button = ThemedButton(
                self.buttons,
                "Lanjut",
                command=self._next_line,
                bg=COLORS["gold"],
                fg=COLORS["ink"],
                hover=COLORS["gold_light"],
                font_size=11,
                bold=True,
            )
            button.pack(side="right", padx=4)
            return

        if self.choices:
            for label, action in self.choices:
                button = ThemedButton(
                    self.buttons,
                    label,
                    command=lambda chosen=action: self._choose(chosen),
                    bg=COLORS["green"],
                    fg=COLORS["white"],
                    hover=COLORS["green_dark"],
                    font_size=11,
                    bold=True,
                )
                button.pack(side="right", padx=4)
        else:
            button = ThemedButton(
                self.buttons,
                "Tutup",
                command=self.close,
                bg=COLORS["green"],
                fg=COLORS["white"],
                hover=COLORS["green_dark"],
                font_size=11,
                bold=True,
            )
            button.pack(side="right", padx=4)

    def _next_line(self) -> None:
        if self.index < len(self.lines) - 1:
            self.index += 1
            self._render_line()

    def _choose(self, action: str) -> None:
        if self.choice_handler:
            self.choice_handler(action)
        if action == "close":
            self.close()

    def close(self) -> None:
        if self.on_close:
            self.on_close()
        self.destroy()
