"""Floating sticky note. Always-on-top, borderless, drag to move, auto-saves."""
import json
import tkinter as tk
from pathlib import Path

HERE = Path(__file__).parent
NOTE_FILE = HERE / "note.txt"
STATE_FILE = HERE / "state.json"

YELLOW = "#FFF59D"
YELLOW_DARK = "#F9E37C"
TEXT_COLOR = "#333333"
CLOSE_COLOR = "#8A7B3A"

DEFAULT_STATE = {"x": 200, "y": 200, "w": 260, "h": 260}


def load_state():
    try:
        return {**DEFAULT_STATE, **json.loads(STATE_FILE.read_text())}
    except (FileNotFoundError, ValueError):
        return dict(DEFAULT_STATE)


def save_state(state):
    STATE_FILE.write_text(json.dumps(state))


def load_note():
    try:
        return NOTE_FILE.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def save_note(text):
    NOTE_FILE.write_text(text, encoding="utf-8")


class StickyNote:
    def __init__(self):
        self.state = load_state()
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry(
            f"{self.state['w']}x{self.state['h']}+{self.state['x']}+{self.state['y']}"
        )
        self.root.configure(bg=YELLOW)

        self._build_header()
        self._build_text()
        self._build_resize_grip()

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Configure>", self._on_configure)

        self._drag_offset = (0, 0)
        self._resize_start = None

    def _build_header(self):
        header = tk.Frame(self.root, bg=YELLOW_DARK, height=22)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)

        header.bind("<ButtonPress-1>", self._start_drag)
        header.bind("<B1-Motion>", self._do_drag)

        close_btn = tk.Label(
            header,
            text="×",
            bg=YELLOW_DARK,
            fg=CLOSE_COLOR,
            font=("Segoe UI", 14, "bold"),
            cursor="hand2",
            padx=8,
        )
        close_btn.pack(side="right")
        close_btn.bind("<Button-1>", lambda e: self.close())

    def _build_text(self):
        self.text = tk.Text(
            self.root,
            bg=YELLOW,
            fg=TEXT_COLOR,
            font=("Segoe UI", 11),
            bd=0,
            highlightthickness=0,
            wrap="word",
            padx=10,
            pady=8,
            insertbackground=TEXT_COLOR,
        )
        self.text.pack(fill="both", expand=True)
        self.text.insert("1.0", load_note())
        self.text.bind("<<Modified>>", self._on_text_change)
        self.text.focus_set()

    def _build_resize_grip(self):
        grip = tk.Label(self.root, text="⇲", bg=YELLOW, fg=CLOSE_COLOR, cursor="size_nw_se")
        grip.place(relx=1.0, rely=1.0, anchor="se")
        grip.bind("<ButtonPress-1>", self._start_resize)
        grip.bind("<B1-Motion>", self._do_resize)

    def _start_drag(self, event):
        self._drag_offset = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _do_drag(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.root.geometry(f"+{x}+{y}")

    def _start_resize(self, event):
        self._resize_start = (event.x_root, event.y_root, self.root.winfo_width(), self.root.winfo_height())

    def _do_resize(self, event):
        if not self._resize_start:
            return
        sx, sy, sw, sh = self._resize_start
        w = max(140, sw + (event.x_root - sx))
        h = max(100, sh + (event.y_root - sy))
        self.root.geometry(f"{w}x{h}")

    def _on_text_change(self, _event):
        if self.text.edit_modified():
            save_note(self.text.get("1.0", "end-1c"))
            self.text.edit_modified(False)

    def _on_configure(self, event):
        if event.widget is self.root:
            self.state = {
                "x": self.root.winfo_x(),
                "y": self.root.winfo_y(),
                "w": self.root.winfo_width(),
                "h": self.root.winfo_height(),
            }

    def close(self):
        save_note(self.text.get("1.0", "end-1c"))
        save_state(self.state)
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    StickyNote().run()
