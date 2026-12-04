"""Floating sticky notes with tabs. Always-on-top, borderless, drag to move, auto-saves.

Every note is stored in notes.json next to this file. Right-click a note's header
(or click its "..." button) for the menu; the keyboard shortcuts are listed there.
"""
import json
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

# Inside a PyInstaller .exe __file__ is a temp folder, so keep notes next to the .exe.
HERE = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
NOTES_FILE = HERE / "notes.json"
# Written by the original single-note version. Imported on first run, never deleted.
OLD_NOTE_FILE = HERE / "note.txt"
OLD_STATE_FILE = HERE / "state.json"

FONT = ("Segoe UI", 11)
TAB_FONT = ("Segoe UI", 9)
ICON_FONT = ("Segoe UI", 12, "bold")
TEXT_COLOR = "#333333"
MIN_W, MIN_H = 160, 120
MAX_TAB_TITLE = 18
SAVE_DELAY_MS = 500

# name -> (body, header, accent). Accent is used for icons and inactive tab titles.
COLORS = {
    "Yellow": ("#FFF59D", "#F9E37C", "#8A7B3A"),
    "Green": ("#D4F5B8", "#BDE89C", "#4E7A33"),
    "Pink": ("#FFCCE0", "#F7B1CC", "#8A3A5E"),
    "Blue": ("#C9E4FF", "#ABD1F7", "#365F8A"),
    "Purple": ("#E4D6FF", "#CDBBF5", "#5C3A8A"),
    "Grey": ("#ECECEC", "#D9D9D9", "#555555"),
}
DEFAULT_COLOR = "Yellow"


def shade(color, factor):
    """Darken a #rrggbb colour (factor below 1)."""
    rgb = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(c * factor) for c in rgb)


# --- storage ---------------------------------------------------------------

def make_tab(title="Tab 1", text=""):
    return {"title": title, "text": text}


def make_note(**values):
    """A note dict with defaults filled in and bad values corrected."""
    note = {
        "x": 200, "y": 200, "w": 260, "h": 260,
        "color": DEFAULT_COLOR, "topmost": True,
        "active_tab": 0, "tabs": [],
    }
    note.update(values)
    note["tabs"] = [{**make_tab(), **tab} for tab in note["tabs"]] or [make_tab()]
    note["active_tab"] = min(max(0, int(note["active_tab"])), len(note["tabs"]) - 1)
    if note["color"] not in COLORS:
        note["color"] = DEFAULT_COLOR
    return note


def load_notes():
    """Return the saved notes, importing the old single-note files the first time."""
    if NOTES_FILE.exists():
        try:
            data = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
            return [make_note(**note) for note in data["notes"]] or [make_note()]
        except (ValueError, KeyError, TypeError):
            # Unreadable file: keep it under another name so nothing is lost.
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            NOTES_FILE.replace(NOTES_FILE.with_name(f"notes.corrupt-{stamp}.json"))
            return [make_note()]
    if OLD_NOTE_FILE.exists():
        try:
            state = json.loads(OLD_STATE_FILE.read_text())
        except (FileNotFoundError, ValueError):
            state = {}
        text = OLD_NOTE_FILE.read_text(encoding="utf-8")
        return [make_note(**state, tabs=[make_tab(text=text)])]
    return [make_note()]


def save_notes(notes):
    tmp = NOTES_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"notes": notes}, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(NOTES_FILE)


# --- application -------------------------------------------------------------

class App:
    """Owns the hidden root window, the list of notes and saving."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self._save_job = None
        self.notes = load_notes()  # every note, including ones closed this session
        self.windows = [NoteWindow(self, note) for note in self.notes]
        self.windows[0].focus()

    def new_note(self, near=None):
        note = make_note()
        if near:
            note.update(x=near["x"] + 30, y=near["y"] + 30, w=near["w"], h=near["h"],
                        color=near["color"], topmost=near["topmost"])
        self.notes.append(note)
        window = NoteWindow(self, note)
        self.windows.append(window)
        window.focus()
        self.schedule_save()

    def close_note(self, window):
        """Take a note off the screen. It is kept and shows again next launch."""
        self.windows.remove(window)
        window.win.destroy()
        if not self.windows:
            self.quit()

    def delete_note(self, window):
        self.notes.remove(window.note)
        self.save_now()
        self.close_note(window)

    def schedule_save(self):
        if self._save_job:
            self.root.after_cancel(self._save_job)
        self._save_job = self.root.after(SAVE_DELAY_MS, self.save_now)

    def save_now(self):
        if self._save_job:
            self.root.after_cancel(self._save_job)
            self._save_job = None
        save_notes(self.notes)

    def quit(self):
        self.save_now()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


class NoteWindow:
    """One sticky note on screen: header, tab bar and one Text widget per tab."""

    def __init__(self, app, note):
        self.app = app
        self.note = note
        self.texts = []  # one tk.Text per tab, same order as note["tabs"]
        self._tab_labels = []
        self._drag_offset = (0, 0)
        self._resize_start = None

        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", note["topmost"])
        self.win.geometry(f"{note['w']}x{note['h']}+{note['x']}+{note['y']}")

        self._build()
        for tab in note["tabs"]:
            self.texts.append(self._make_text(tab["text"]))
        self._apply_colors()
        self.win.bind("<Configure>", self._on_configure)

    # -- building --------------------------------------------------------

    def _build(self):
        self.inner = tk.Frame(self.win)
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)

        self.header = tk.Frame(self.inner, height=24)
        self.header.pack(side="top", fill="x")
        self.header.pack_propagate(False)
        self.close_btn = tk.Label(self.header, text="×", font=ICON_FONT, cursor="hand2", padx=8)
        self.close_btn.pack(side="right")
        self.close_btn.bind("<Button-1>", lambda e: self.app.close_note(self))
        self.menu_btn = tk.Label(self.header, text="⋯", font=ICON_FONT, cursor="hand2", padx=4)
        self.menu_btn.pack(side="right")
        self.menu_btn.bind("<Button-1>", self._show_menu)

        self.tabbar = tk.Frame(self.inner)
        self.tabbar.pack(side="top", fill="x")
        self.add_tab_btn = tk.Label(self.tabbar, text="+", font=TAB_FONT, cursor="hand2", padx=7, pady=3)
        self.add_tab_btn.bind("<Button-1>", lambda e: self.add_tab())

        self.body = tk.Frame(self.inner)
        self.body.pack(fill="both", expand=True)

        for bar in (self.header, self.tabbar):
            bar.bind("<ButtonPress-1>", self._start_drag)
            bar.bind("<B1-Motion>", self._do_drag)
            bar.bind("<Button-3>", self._show_menu)

        self.grip = tk.Label(self.inner, text="⇲", cursor="size_nw_se")
        self.grip.place(relx=1.0, rely=1.0, anchor="se")
        self.grip.bind("<ButtonPress-1>", self._start_resize)
        self.grip.bind("<B1-Motion>", self._do_resize)

    def _make_text(self, content):
        body, header, _ = COLORS[self.note["color"]]
        text = tk.Text(
            self.body, font=FONT, bd=0, highlightthickness=0, wrap="word", padx=10, pady=8,
            undo=True, maxundo=-1,
            bg=body, fg=TEXT_COLOR, insertbackground=TEXT_COLOR, selectbackground=shade(header, 0.92),
        )
        text.insert("1.0", content)
        text.edit_reset()  # Ctrl+Z must not undo the loaded text
        text.edit_modified(False)
        text.bind("<<Modified>>", self._on_text_change)

        def shortcut(action):
            def handler(_event):
                action()
                return "break"
            return handler

        text.bind("<Control-t>", shortcut(self.add_tab))
        text.bind("<Control-w>", shortcut(lambda: self.delete_tab(self.note["active_tab"])))
        text.bind("<Control-Tab>", shortcut(lambda: self.select_tab(self.note["active_tab"] + 1)))
        text.bind("<Control-Shift-Tab>", shortcut(lambda: self.select_tab(self.note["active_tab"] - 1)))
        text.bind("<Control-n>", shortcut(lambda: self.app.new_note(self.note)))
        text.bind("<Control-a>", shortcut(lambda: text.tag_add("sel", "1.0", "end-1c")))
        return text

    def _apply_colors(self):
        body, header, accent = COLORS[self.note["color"]]
        self.win.configure(bg=shade(header, 0.85))
        self.inner.configure(bg=body)
        self.header.configure(bg=header)
        self.tabbar.configure(bg=header)
        self.body.configure(bg=body)
        for widget in (self.close_btn, self.menu_btn, self.add_tab_btn):
            widget.configure(bg=header, fg=accent)
        self.grip.configure(bg=body, fg=accent)
        for text in self.texts:
            text.configure(bg=body, selectbackground=shade(header, 0.92))
        self._refresh_tabs()

    def _refresh_tabs(self):
        """Rebuild the tab bar and show the active tab's text."""
        body, header, accent = COLORS[self.note["color"]]
        for label in self._tab_labels:
            label.destroy()
        self._tab_labels = []
        self.add_tab_btn.pack_forget()

        active = self.note["active_tab"]
        for index, tab in enumerate(self.note["tabs"]):
            title = tab["title"]
            if len(title) > MAX_TAB_TITLE:
                title = title[:MAX_TAB_TITLE - 1] + "…"
            is_active = index == active
            label = tk.Label(
                self.tabbar, text=title, font=TAB_FONT, padx=9, pady=3, cursor="hand2",
                bg=body if is_active else shade(header, 0.94),
                fg=TEXT_COLOR if is_active else accent,
            )
            label.pack(side="left", padx=(0, 1))
            label.bind("<Button-1>", lambda e, i=index: self.select_tab(i))
            label.bind("<Double-Button-1>", lambda e, i=index: self.rename_tab(i))
            label.bind("<Button-3>", lambda e, i=index: self._tab_menu(i, e))
            self._tab_labels.append(label)
        self.add_tab_btn.pack(side="left")

        for index, text in enumerate(self.texts):
            if index == active:
                text.pack(fill="both", expand=True)
            else:
                text.pack_forget()
        self.grip.lift()

    # -- tabs ------------------------------------------------------------

    def select_tab(self, index):
        self.note["active_tab"] = index % len(self.note["tabs"])
        self._refresh_tabs()
        self.texts[self.note["active_tab"]].focus_set()
        self.app.schedule_save()

    def add_tab(self):
        self.note["tabs"].append(make_tab(f"Tab {len(self.note['tabs']) + 1}"))
        self.texts.append(self._make_text(""))
        self.select_tab(len(self.texts) - 1)

    def delete_tab(self, index):
        if len(self.note["tabs"]) == 1:
            return
        tab = self.note["tabs"][index]
        if tab["text"].strip() and not messagebox.askyesno(
            "Delete tab", f"Delete the tab “{tab['title']}”?\nIts text will be lost.", parent=self.win
        ):
            return
        del self.note["tabs"][index]
        self.texts.pop(index).destroy()
        self.select_tab(min(index, len(self.note["tabs"]) - 1))

    def rename_tab(self, index):
        """Edit the tab title in place; Enter or clicking away keeps it, Escape cancels."""
        body, _, accent = COLORS[self.note["color"]]
        label = self._tab_labels[index]
        tab = self.note["tabs"][index]
        entry = tk.Entry(
            self.tabbar, font=TAB_FONT, bd=0, highlightthickness=1,
            highlightbackground=accent, highlightcolor=accent,
            bg=body, fg=TEXT_COLOR, insertbackground=TEXT_COLOR,
        )
        entry.insert(0, tab["title"])
        entry.select_range(0, "end")
        entry.place(in_=label, x=0, y=0, width=max(label.winfo_width(), 110), relheight=1.0)
        entry.focus_set()
        done = False

        def finish(keep):
            nonlocal done
            if done:
                return
            done = True
            title = entry.get().strip()
            entry.destroy()
            if keep and title:
                tab["title"] = title
                self.app.schedule_save()
            self._refresh_tabs()
            self.texts[self.note["active_tab"]].focus_set()

        entry.bind("<Return>", lambda e: finish(True))
        entry.bind("<Escape>", lambda e: finish(False))
        entry.bind("<FocusOut>", lambda e: finish(True))

    def _tab_menu(self, index, event):
        self.select_tab(index)
        self._show_menu(event)

    # -- menu ------------------------------------------------------------

    def _show_menu(self, event):
        active = self.note["active_tab"]
        menu = tk.Menu(self.win, tearoff=0)
        menu.add_command(label="New note", accelerator="Ctrl+N", command=lambda: self.app.new_note(self.note))
        menu.add_command(label="New tab", accelerator="Ctrl+T", command=self.add_tab)
        menu.add_command(label="Rename tab", accelerator="Double-click", command=lambda: self.rename_tab(active))
        menu.add_command(label="Delete tab", accelerator="Ctrl+W", command=lambda: self.delete_tab(active),
                         state="normal" if len(self.note["tabs"]) > 1 else "disabled")
        menu.add_separator()

        colors = tk.Menu(menu, tearoff=0)
        menu.color_var = tk.StringVar(value=self.note["color"])
        for name in COLORS:
            colors.add_radiobutton(label=name, value=name, variable=menu.color_var,
                                   command=lambda n=name: self.set_color(n))
        menu.add_cascade(label="Colour", menu=colors)
        menu.topmost_var = tk.BooleanVar(value=self.note["topmost"])
        menu.add_checkbutton(label="Always on top", variable=menu.topmost_var, command=self.toggle_topmost)
        menu.add_separator()
        menu.add_command(label="Delete this note…", command=self.delete_note)
        menu.add_command(label="Quit (notes are saved)", command=self.app.quit)
        menu.tk_popup(event.x_root, event.y_root)

    def set_color(self, name):
        self.note["color"] = name
        self._apply_colors()
        self.app.schedule_save()

    def toggle_topmost(self):
        self.note["topmost"] = not self.note["topmost"]
        self.win.attributes("-topmost", self.note["topmost"])
        self.app.schedule_save()

    def delete_note(self):
        if messagebox.askyesno(
            "Delete note", "Delete this note and all of its tabs?\nThis cannot be undone.", parent=self.win
        ):
            self.app.delete_note(self)

    # -- events ----------------------------------------------------------

    def focus(self):
        self.win.lift()
        self.texts[self.note["active_tab"]].focus_force()

    def _on_text_change(self, event):
        text = event.widget
        if text.edit_modified():
            self.note["tabs"][self.texts.index(text)]["text"] = text.get("1.0", "end-1c")
            text.edit_modified(False)
            self.app.schedule_save()

    def _on_configure(self, event):
        if event.widget is self.win:
            self.note.update(x=self.win.winfo_x(), y=self.win.winfo_y(),
                             w=self.win.winfo_width(), h=self.win.winfo_height())
            self.app.schedule_save()

    def _start_drag(self, event):
        self.win.lift()
        self._drag_offset = (event.x_root - self.win.winfo_x(), event.y_root - self.win.winfo_y())

    def _do_drag(self, event):
        self.win.geometry(f"+{event.x_root - self._drag_offset[0]}+{event.y_root - self._drag_offset[1]}")

    def _start_resize(self, event):
        self._resize_start = (event.x_root, event.y_root, self.win.winfo_width(), self.win.winfo_height())

    def _do_resize(self, event):
        if not self._resize_start:
            return
        sx, sy, sw, sh = self._resize_start
        w = max(MIN_W, sw + (event.x_root - sx))
        h = max(MIN_H, sh + (event.y_root - sy))
        self.win.geometry(f"{w}x{h}")


if __name__ == "__main__":
    App().run()
