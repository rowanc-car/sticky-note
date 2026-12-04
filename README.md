# Sticky Note

Floating sticky notes for the Windows desktop. Borderless, always on top, drag to
move, resize from the bottom-right corner. Everything you type is saved
automatically to `notes.json` next to the script.

## Using it

- **Tabs**: each note has a tab bar. Click `+` to add a tab, click a tab to switch,
  double-click a tab to rename it.
- **Menu**: click the `⋯` button or right-click the header / tab bar for
  New note, New tab, Rename tab, Delete tab, Colour, Always on top, Delete note, Quit.
- **×** closes a note for now. It comes back the next time you launch the app.
  To get rid of a note for good use *Delete this note…* in the menu.
- Closing the last note quits the app. All notes are saved.

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| Ctrl+N | New note |
| Ctrl+T | New tab |
| Ctrl+W | Delete current tab (asks first if it has text) |
| Ctrl+Tab / Ctrl+Shift+Tab | Next / previous tab |
| Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+A | Select all |

## Setup

Run `python _setup.py` once to create a Desktop shortcut that launches
`sticky.pyw` with `pythonw.exe` (no console window). Pin the shortcut to the
taskbar or Start menu if you like.

The first launch imports `note.txt` and `state.json` from the old single-note
version into the first tab of the first note. The old files are left untouched.
