#!/usr/bin/env python3
"""File Organizer - sort the files in a folder into category subfolders.

Pick a folder, press Organize, and every file at the top level of that folder
moves into a subfolder named after its type (Images, Videos, Documents, ...).
Nothing outside the chosen folder is touched, existing folders and hidden
files are left alone, and Undo puts the last operation back where it was.

Standard library only: no pip install needed.
"""

from __future__ import annotations

import shutil
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, ttk

APP_TITLE = "File Organizer"
OTHERS = "Others"


def resource_path(name: str) -> Path:
    """Path to a bundled file, both in source and inside a PyInstaller build."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / name
    return Path(__file__).resolve().parent / name


# Category folder name -> extensions that belong to it (lower case, with dot).
CATEGORIES: list[tuple[str, tuple[str, ...]]] = [
    ("Images", (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg")),
    ("Videos", (".mp4", ".mkv", ".mov", ".avi", ".webm")),
    ("Documents", (".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv")),
    ("Audio", (".mp3", ".wav", ".m4a", ".flac", ".ogg")),
    ("Archives", (".zip", ".rar", ".7z", ".tar", ".gz")),
    ("Programs", (".exe", ".msi", ".apk", ".deb", ".dmg")),
]

EXTENSION_TO_CATEGORY: dict[str, str] = {
    ext: name for name, extensions in CATEGORIES for ext in extensions
}

# Kept together so "backup.tar.gz" becomes "backup.tar (1).gz", not "backup (1).tar.gz".
MULTI_SUFFIXES = (".tar.gz", ".tar.bz2", ".tar.xz")

# Colours.
BG = "#eef1f6"
CARD = "#ffffff"
TEXT = "#1f2430"
MUTED = "#6b7280"
BORDER = "#d8dee9"
ACCENT = "#2563eb"
ACCENT_ACTIVE = "#1d4ed8"
ROW_ALT = "#f6f8fc"
OK = "#0f7b3f"
WARN = "#b45309"


# --------------------------------------------------------------------------- #
# Organizing logic (no UI in here, so it can be tested on its own)
# --------------------------------------------------------------------------- #
def category_for(path: Path) -> str:
    """Return the category folder name for a file path."""
    return EXTENSION_TO_CATEGORY.get(path.suffix.lower(), OTHERS)


def split_name(name: str) -> tuple[str, str]:
    """Split a file name into (stem, suffix), keeping .tar.gz style suffixes whole."""
    lower = name.lower()
    for suffix in MULTI_SUFFIXES:
        if lower.endswith(suffix):
            return name[: -len(suffix)], name[-len(suffix):]
    stem = Path(name).stem
    return stem, name[len(stem):]


def unique_destination(target: Path) -> Path:
    """Return target, or name (1).ext / name (2).ext ... if that name is taken."""
    if not target.exists():
        return target
    stem, suffix = split_name(target.name)
    counter = 1
    while True:
        candidate = target.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def collect_files(folder: Path) -> list[Path]:
    """Files at the top level of folder: no subfolders, no hidden files."""
    files = []
    for path in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if path.name.startswith("."):
            continue
        if not path.is_file():
            continue
        files.append(path)
    return files


def organize_folder(folder: Path) -> dict:
    """Move files into category subfolders. Returns a report of what happened."""
    moves: list[tuple[Path, Path]] = []
    errors: list[tuple[str, str]] = []
    created_dirs: list[Path] = []

    for path in collect_files(folder):
        category = category_for(path)
        destination_dir = folder / category
        try:
            if not destination_dir.exists():
                destination_dir.mkdir()
                created_dirs.append(destination_dir)
            destination = unique_destination(destination_dir / path.name)
            shutil.move(str(path), str(destination))
        except OSError as exc:
            errors.append((path.name, str(exc)))
            continue
        moves.append((path, destination))

    return {"moves": moves, "errors": errors, "created_dirs": created_dirs}


def undo_operation(operation: dict) -> dict:
    """Move a previous operation's files back and drop the folders it created."""
    restored: list[tuple[Path, Path]] = []
    errors: list[tuple[str, str]] = []

    for original, moved_to in reversed(operation["moves"]):
        try:
            if not moved_to.exists():
                errors.append((moved_to.name, "file is no longer there"))
                continue
            destination = unique_destination(original)
            shutil.move(str(moved_to), str(destination))
        except OSError as exc:
            errors.append((moved_to.name, str(exc)))
            continue
        restored.append((moved_to, destination))

    for folder in reversed(operation["created_dirs"]):
        try:
            folder.rmdir()  # only succeeds while it is empty
        except OSError:
            pass

    return {"restored": restored, "errors": errors}


# --------------------------------------------------------------------------- #
# The window
# --------------------------------------------------------------------------- #
class FileOrganizerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.folder: Path | None = None
        self.history: list[dict] = []  # newest operation last

        self.family = self._pick_font_family()
        self.folder_var = tk.StringVar(value="No folder selected")
        self.summary_var = tk.StringVar(value="No files moved yet")
        self.status_var = tk.StringVar(value="Choose a folder to get started.")

        self._build_window()
        self._refresh_undo_button()

    # -- construction ------------------------------------------------------- #
    def _pick_font_family(self) -> str:
        families = set(tkfont.families(self.root))
        for name in ("DejaVu Sans", "Segoe UI", "Helvetica Neue", "Arial", "Liberation Sans"):
            if name in families:
                return name
        return "Helvetica"

    def _font(self, size: int, weight: str = "normal") -> tuple:
        return (self.family, size, weight)

    def _button(self, parent: tk.Misc, text: str, command, primary: bool = False):
        """Flat button inside a 1px frame, so it keeps a visible outline."""
        if primary:
            background, foreground, active, edge = ACCENT, "#ffffff", ACCENT_ACTIVE, ACCENT
        else:
            background, foreground, active, edge = CARD, TEXT, "#eef2f9", BORDER
        frame = tk.Frame(parent, bg=edge, bd=0, highlightthickness=0)
        button = tk.Button(
            frame,
            text=text,
            command=command,
            font=self._font(10, "bold"),
            bg=background,
            fg=foreground,
            activebackground=active,
            activeforeground=foreground,
            disabledforeground="#9aa3b2",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=18,
            pady=8,
            cursor="hand2",
        )
        button.pack(padx=1, pady=1)
        return frame, button

    def _build_window(self) -> None:
        self.root.title(APP_TITLE)
        self.root.geometry("900x700")
        self.root.minsize(780, 580)
        self.root.configure(bg=BG)

        outer = tk.Frame(self.root, bg=BG, padx=20, pady=18)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x")
        tk.Label(
            header, text=APP_TITLE, bg=BG, fg=TEXT, font=self._font(20, "bold")
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Pick a folder and sort its files into tidy category folders.",
            bg=BG,
            fg=MUTED,
            font=self._font(10),
        ).pack(anchor="w", pady=(4, 0))

        # Packed before the card so it always keeps its space at the bottom.
        self.status_label = tk.Label(
            outer,
            textvariable=self.status_var,
            bg=BG,
            fg=MUTED,
            font=self._font(10),
            anchor="w",
        )
        self.status_label.pack(side="bottom", fill="x", pady=(12, 0))

        card = tk.Frame(outer, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True, pady=(16, 0))
        inner = tk.Frame(card, bg=CARD, padx=18, pady=18)
        inner.pack(fill="both", expand=True)

        # Folder picker.
        tk.Label(inner, text="FOLDER", bg=CARD, fg=MUTED, font=self._font(9, "bold")).pack(
            anchor="w"
        )
        picker = tk.Frame(inner, bg=CARD)
        picker.pack(fill="x", pady=(6, 0))
        picker.columnconfigure(0, weight=1)

        field = tk.Frame(picker, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        field.grid(row=0, column=0, sticky="ew")
        self.folder_entry = tk.Entry(
            field,
            textvariable=self.folder_var,
            state="readonly",
            readonlybackground=CARD,
            relief="flat",
            bd=0,
            highlightthickness=0,
            fg=TEXT,
            font=self._font(10),
        )
        self.folder_entry.pack(fill="x", padx=10, pady=9)

        choose_frame, self.choose_button = self._button(picker, "Choose Folder", self.choose_folder)
        choose_frame.grid(row=0, column=1, padx=(10, 0))

        # Actions.
        actions = tk.Frame(inner, bg=CARD)
        actions.pack(fill="x", pady=(16, 0))
        organize_frame, self.organize_button = self._button(
            actions, "Organize", self.organize, primary=True
        )
        organize_frame.pack(side="left")
        undo_frame, self.undo_button = self._button(actions, "Undo", self.undo)
        undo_frame.pack(side="left", padx=(10, 0))

        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(18, 0))

        # Results.
        results_head = tk.Frame(inner, bg=CARD)
        results_head.pack(fill="x", pady=(16, 0))
        tk.Label(
            results_head, text="RESULT", bg=CARD, fg=MUTED, font=self._font(9, "bold")
        ).pack(anchor="w")
        self.summary_label = tk.Label(
            results_head,
            textvariable=self.summary_var,
            bg=CARD,
            fg=TEXT,
            font=self._font(12, "bold"),
        )
        self.summary_label.pack(anchor="w", pady=(4, 0))

        table_wrap = tk.Frame(inner, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        table_wrap.pack(fill="both", expand=True, pady=(10, 0))

        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure(
            "Treeview",
            background=CARD,
            fieldbackground=CARD,
            foreground=TEXT,
            rowheight=27,
            borderwidth=0,
            font=self._font(10),
        )
        style.configure(
            "Treeview.Heading",
            background="#f1f4f9",
            foreground=MUTED,
            font=self._font(9, "bold"),
            relief="flat",
            padding=(10, 7),
        )
        style.map("Treeview", background=[("selected", "#dbe7ff")], foreground=[("selected", TEXT)])

        self.tree = ttk.Treeview(
            table_wrap,
            columns=("file", "category", "destination"),
            show="headings",
            selectmode="browse",
            height=12,
        )
        self.tree.heading("file", text="File", anchor="w")
        self.tree.heading("category", text="Category", anchor="w")
        self.tree.heading("destination", text="Moved to", anchor="w")
        self.tree.column("file", width=270, anchor="w", stretch=True)
        self.tree.column("category", width=120, anchor="w", stretch=False)
        self.tree.column("destination", width=320, anchor="w", stretch=True)
        self.tree.tag_configure("odd", background=CARD)
        self.tree.tag_configure("even", background=ROW_ALT)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    # -- helpers ------------------------------------------------------------ #
    def _set_status(self, message: str, colour: str = MUTED) -> None:
        self.status_var.set(message)
        self.status_label.configure(fg=colour)

    def _refresh_undo_button(self) -> None:
        self.undo_button.configure(state="normal" if self.history else "disabled")

    def _fill_table(self, rows: list[tuple[str, str, str]]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, (name, category, destination) in enumerate(rows):
            tag = "even" if index % 2 else "odd"
            self.tree.insert("", "end", values=(name, category, destination), tags=(tag,))

    # -- actions ------------------------------------------------------------ #
    def choose_folder(self) -> None:
        selected = filedialog.askdirectory(title="Choose a folder to organize")
        if not selected:
            return
        self.folder = Path(selected)
        self.folder_var.set(str(self.folder))
        self.history.clear()
        self._refresh_undo_button()
        self._fill_table([])
        self.summary_var.set("No files moved yet")
        try:
            count = len(collect_files(self.folder))
        except OSError as exc:
            self._set_status(f"Cannot read that folder: {exc}", WARN)
            return
        self._set_status(f"{count} file(s) ready to organize in this folder.")

    def organize(self) -> None:
        if self.folder is None:
            self._set_status("Choose a folder first.", WARN)
            return
        if not self.folder.is_dir():
            self._set_status("That folder is no longer there. Choose another one.", WARN)
            return

        try:
            report = organize_folder(self.folder)
        except OSError as exc:
            self._set_status(f"Could not organize this folder: {exc}", WARN)
            return

        moves = report["moves"]
        errors = report["errors"]
        if moves:
            self.history.append(report)

        rows = [
            (
                original.name,
                moved_to.parent.name,
                f"{moved_to.parent.name}/{moved_to.name}",
            )
            for original, moved_to in moves
        ]
        self._fill_table(rows)
        self._refresh_undo_button()

        if not moves and not errors:
            self.summary_var.set("Nothing to organize")
            self._set_status("This folder has no files to move.")
            return

        folders_used = len({moved_to.parent.name for _, moved_to in moves})
        summary = f"Moved {len(moves)} file(s) into {folders_used} folder(s)"
        if errors:
            summary += f" · {len(errors)} skipped"
        self.summary_var.set(summary)

        if errors:
            first_name, reason = errors[0]
            self._set_status(f"Done, with problems. {first_name}: {reason}", WARN)
        else:
            self._set_status("Done. Press Undo to put everything back.", OK)

    def undo(self) -> None:
        if not self.history:
            self._set_status("Nothing to undo.", WARN)
            return

        operation = self.history.pop()
        report = undo_operation(operation)
        restored = report["restored"]
        errors = report["errors"]
        self._refresh_undo_button()

        rows = [
            (moved_to.name, "Restored", restored_to.name)
            for moved_to, restored_to in restored
        ]
        self._fill_table(rows)

        summary = f"Restored {len(restored)} file(s) to their original names"
        if errors:
            summary += f" · {len(errors)} could not be moved back"
        self.summary_var.set(summary)

        if errors:
            name, reason = errors[0]
            self._set_status(f"Undo finished with problems. {name}: {reason}", WARN)
        else:
            self._set_status("Undo complete. Files are back where they were.", OK)


def main() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "IbrahimShams.FileOrganizer"
            )
        except Exception:
            pass

    root = tk.Tk()
    try:
        icon = resource_path("icon.ico")
        if icon.exists():
            root.iconbitmap(default=str(icon))
    except Exception:
        pass
    FileOrganizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
