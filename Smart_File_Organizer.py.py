"""
Smart File Organizer - Auto Sorting System
==========================================
Python desktop application using tkinter (no external dependencies).

Modules implemented:
  01 - Directory Scanner
  02 - File Extension Identifier
  03 - File Categorization
  04 - Folder Management
  05 - File Sorting & Movement
  06 - Real-Time Monitoring
  07 - On-Demand Execution
  08 - Error Handling & Conflict Resolution

Run:  python smart_file_organizer.py
"""

import os
import shutil
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from collections import defaultdict


# ─────────────────────────────────────────────
#  MODULE 03 · CATEGORY RULES
# ─────────────────────────────────────────────
CATEGORIES = {
    # ── Predefined document-type folders ──────────────────────────────
    "pdf": {
        "extensions": {".pdf"},
        "color": "#ff6b6b",
        "icon": "📕",
    },
    "docx": {
        "extensions": {".doc", ".docx", ".odt", ".rtf"},
        "color": "#4a9eff",
        "icon": "📝",
    },
    "xlsx": {
        "extensions": {".xlsx", ".xls", ".csv"},
        "color": "#00e5a0",
        "icon": "📊",
    },
    "pptx": {
        "extensions": {".pptx", ".ppt"},
        "color": "#f9a825",
        "icon": "📽️",
    },
    "txt": {
        "extensions": {".txt", ".md"},
        "color": "#90a4ae",
        "icon": "📄",
    },
    # ── Other media / file categories ─────────────────────────────────
    "Images": {
        "extensions": {".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
                       ".bmp", ".tiff", ".tif", ".ico", ".raw", ".heic"},
        "color": "#f9a825",
        "icon": "🖼️",
    },
    "Videos": {
        "extensions": {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv",
                       ".webm", ".m4v", ".3gp"},
        "color": "#e040fb",
        "icon": "🎬",
    },
    "Audio": {
        "extensions": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a",
                       ".wma", ".opus"},
        "color": "#00e5a0",
        "icon": "🎵",
    },
    "Code": {
        "extensions": {".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".htm", ".css",
                       ".cpp", ".c", ".h", ".java", ".go", ".rs", ".php",
                       ".rb", ".sh", ".bat", ".json", ".xml", ".yaml",
                       ".yml", ".sql", ".kt", ".swift"},
        "color": "#ff6b6b",
        "icon": "💻",
    },
    "Archives": {
        "extensions": {".zip", ".rar", ".tar", ".gz", ".7z", ".bz2",
                       ".xz", ".iso", ".dmg"},
        "color": "#ff9f40",
        "icon": "📦",
    },
    "Others": {
        "extensions": set(),   # catch-all
        "color": "#90a4ae",
        "icon": "❓",
    },
}


# ─────────────────────────────────────────────
#  MODULE 02 · FILE EXTENSION IDENTIFIER
# ─────────────────────────────────────────────
def identify_category(filename: str) -> str:
    """Return the category name for a given filename."""
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    for category, info in CATEGORIES.items():
        if category != "Others" and ext in info["extensions"]:
            return category
    return "Others"


# ─────────────────────────────────────────────
#  MODULE 08 · CONFLICT RESOLUTION HELPER
# ─────────────────────────────────────────────
def resolve_conflict(dest_path: str) -> str:
    """If dest_path already exists, append a counter to avoid overwriting."""
    if not os.path.exists(dest_path):
        return dest_path
    base, ext = os.path.splitext(dest_path)
    counter = 1
    while os.path.exists(f"{base}_{counter}{ext}"):
        counter += 1
    return f"{base}_{counter}{ext}"


# ─────────────────────────────────────────────
#  CORE ORGANIZER LOGIC  (Modules 01, 04, 05)
# ─────────────────────────────────────────────
class FileOrganizer:
    def __init__(self, log_callback, stats_callback):
        self.log = log_callback
        self.update_stats = stats_callback
        self._stop_monitor = threading.Event()
        self._monitor_thread = None

    # Module 01 - Directory Scanner
    def scan_directory(self, directory: str) -> list[str]:
        """Return list of files (not directories) directly inside directory."""
        try:
            entries = os.scandir(directory)
            return [
                e.name for e in entries
                if e.is_file() and not e.name.startswith(".")
            ]
        except PermissionError as exc:
            self.log(f"❌ Permission denied: {exc}", "error")
            return []

    # Module 07 - On-Demand Execution
    def organize(self, directory: str, progress_cb=None):
        """Scan, categorize, and move all unsorted files in directory."""
        files = self.scan_directory(directory)
        if not files:
            self.log("ℹ  No files found in the selected directory.", "info")
            return

        self.log(f"📂 Found {len(files)} file(s) - starting sort...", "info")
        moved = defaultdict(int)

        for idx, filename in enumerate(files):
            src = os.path.join(directory, filename)

            # Module 02 - identify extension
            category = identify_category(filename)
            cat_info = CATEGORIES[category]

            # Module 04 - ensure destination folder exists
            dest_folder = os.path.join(directory, category)
            os.makedirs(dest_folder, exist_ok=True)

            # Module 08 - conflict resolution
            dest_path = resolve_conflict(os.path.join(dest_folder, filename))
            final_name = os.path.basename(dest_path)

            # Module 05 - move file
            try:
                shutil.move(src, dest_path)
                display = (
                    f"{final_name}" if final_name == filename
                    else f"{filename} → {final_name} (renamed)"
                )
                self.log(
                    f"  {cat_info['icon']}  {display}  ⟶  {category}/",
                    "move",
                )
                moved[category] += 1
            except Exception as exc:
                self.log(f"❌ Could not move '{filename}': {exc}", "error")

            if progress_cb:
                progress_cb(idx + 1, len(files))

        # summary
        summary = "  |  ".join(
            f"{CATEGORIES[c]['icon']} {c}: {n}" for c, n in moved.items()
        )
        self.log(f"✅ Done!  {summary}", "success")
        self.update_stats(directory)

    # Module 06 - Real-Time Monitoring (polling every 2 s)
    def start_monitor(self, directory: str):
        self._stop_monitor.clear()
        known = set(self.scan_directory(directory))
        self.log("▶  Real-time monitoring started.", "success")

        def _watch():
            nonlocal known
            while not self._stop_monitor.is_set():
                time.sleep(2)
                try:
                    current = set(self.scan_directory(directory))
                    new_files = current - known
                    if new_files:
                        for fname in new_files:
                            self.log(f"🔔 New file detected: {fname}", "info")
                            category = identify_category(fname)
                            dest_folder = os.path.join(directory, category)
                            os.makedirs(dest_folder, exist_ok=True)
                            src = os.path.join(directory, fname)
                            dest = resolve_conflict(
                                os.path.join(dest_folder, fname)
                            )
                            shutil.move(src, dest)
                            self.log(
                                f"  {CATEGORIES[category]['icon']}  {fname}"
                                f"  ⟶  {category}/",
                                "move",
                            )
                        known = set(self.scan_directory(directory))
                        self.update_stats(directory)
                except Exception as exc:
                    self.log(f"⚠  Monitor error: {exc}", "error")

        self._monitor_thread = threading.Thread(target=_watch, daemon=True)
        self._monitor_thread.start()

    def stop_monitor(self):
        self._stop_monitor.set()
        self.log("■  Real-time monitoring stopped.", "warn")


# ─────────────────────────────────────────────
#  GUI  - dark terminal-style tkinter interface
# ─────────────────────────────────────────────

DARK_BG      = "#0a1520"
PANEL_BG     = "#0d1a26"
SIDEBAR_BG   = "#0b1720"
BORDER       = "#1e3448"
TEXT_MAIN    = "#c8dde8"
TEXT_DIM     = "#3a6080"
ACCENT_BLUE  = "#4a9eff"
ACCENT_GREEN = "#00e5a0"
ACCENT_RED   = "#ff6b6b"
ACCENT_AMBER = "#f9a825"
MONO_FONT    = ("Courier New", 10)
MONO_BOLD    = ("Courier New", 10, "bold")
TITLE_FONT   = ("Courier New", 13, "bold")
SMALL_FONT   = ("Courier New", 9)

LOG_COLORS = {
    "info":    ACCENT_BLUE,
    "move":    "#e040fb",
    "success": ACCENT_GREEN,
    "warn":    ACCENT_AMBER,
    "error":   ACCENT_RED,
}


class SmartFileOrganizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart File Organizer - Auto Sorting System")
        self.geometry("1100x700")
        self.minsize(900, 580)
        self.configure(bg=DARK_BG)
        self.resizable(True, True)

        self._directory = tk.StringVar(value="")
        self._realtime  = tk.BooleanVar(value=False)
        self._progress  = tk.DoubleVar(value=0)

        self.organizer = FileOrganizer(
            log_callback=self._log,
            stats_callback=self._refresh_stats,
        )

        self._build_ui()
        self._log("Smart File Organizer ready. Select a directory to begin.", "info")

    # ── UI BUILD ─────────────────────────────────────────────────────

    def _build_ui(self):
        self._build_header()
        self._build_body()

    def _build_header(self):
        hdr = tk.Frame(self, bg="#0d1f2d", height=64)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="🗂  SmartOrganizer", font=("Courier New", 14, "bold"),
            bg="#0d1f2d", fg="#e0f0ff",
        ).pack(side=tk.LEFT, padx=20, pady=14)

        tk.Label(
            hdr, text="Auto File Sorting System",
            font=SMALL_FONT, bg="#0d1f2d", fg=TEXT_DIM,
        ).pack(side=tk.LEFT, padx=0, pady=14)

        # separator line
        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill=tk.X)

    def _build_body(self):
        body = tk.Frame(self, bg=DARK_BG)
        body.pack(fill=tk.BOTH, expand=True)

        # Main panel (left) + Sidebar (right)
        self._build_main(body)
        self._build_sidebar(body)

    def _build_main(self, parent):
        main = tk.Frame(parent, bg=DARK_BG)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Directory picker
        dir_frame = tk.Frame(main, bg=PANEL_BG, pady=10)
        dir_frame.pack(fill=tk.X, padx=0)
        tk.Frame(dir_frame, bg=BORDER, height=1).pack(fill=tk.X)
        inner = tk.Frame(dir_frame, bg=PANEL_BG)
        inner.pack(fill=tk.X, padx=16, pady=10)

        tk.Label(inner, text="DIRECTORY", font=SMALL_FONT,
                 bg=PANEL_BG, fg=TEXT_DIM).pack(side=tk.LEFT)

        self._dir_entry = tk.Entry(
            inner, textvariable=self._directory,
            font=MONO_FONT, bg="#060e16", fg=ACCENT_BLUE,
            insertbackground=ACCENT_BLUE, relief=tk.FLAT,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT_BLUE,
        )
        self._dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, ipady=5)

        self._browse_btn = self._make_button(
            inner, "Browse...", ACCENT_BLUE, self._browse, width=10
        )
        self._browse_btn.pack(side=tk.LEFT)
        tk.Frame(dir_frame, bg=BORDER, height=1).pack(fill=tk.X)

        # Notebook (tabs)
        style = ttk.Style(self)
        style.theme_use("default")
        style.configure("Dark.TNotebook",          background=DARK_BG,  borderwidth=0)
        style.configure("Dark.TNotebook.Tab",
                        background=PANEL_BG, foreground=TEXT_DIM,
                        font=("Courier New", 9, "bold"),
                        padding=[16, 8])
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", DARK_BG)],
                  foreground=[("selected", ACCENT_BLUE)])

        nb = ttk.Notebook(main, style="Dark.TNotebook")
        nb.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self._build_files_tab(nb)
        self._build_stats_tab(nb)

    def _build_files_tab(self, nb):
        frame = tk.Frame(nb, bg=DARK_BG)
        nb.add(frame, text="  📁  Files  ")

        # progress
        prog_frame = tk.Frame(frame, bg=DARK_BG)
        prog_frame.pack(fill=tk.X, padx=18, pady=(12, 4))
        tk.Label(prog_frame, text="SORT PROGRESS", font=SMALL_FONT,
                 bg=DARK_BG, fg=TEXT_DIM).pack(side=tk.LEFT)
        self._pct_label = tk.Label(prog_frame, text="0%", font=SMALL_FONT,
                                   bg=DARK_BG, fg=ACCENT_BLUE)
        self._pct_label.pack(side=tk.RIGHT)

        bar_bg = tk.Frame(frame, bg=BORDER, height=4)
        bar_bg.pack(fill=tk.X, padx=18, pady=(0, 12))
        self._prog_fill = tk.Frame(bar_bg, bg=ACCENT_GREEN, height=4)
        self._prog_fill.place(x=0, y=0, relheight=1, relwidth=0)

        # file list
        list_frame = tk.Frame(frame, bg=DARK_BG)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=18, pady=(0, 12))

        tk.Label(list_frame, text="ACTIVITY LOG", font=SMALL_FONT,
                 bg=DARK_BG, fg=TEXT_DIM).pack(anchor="w", pady=(0, 6))

        log_bg = tk.Frame(list_frame, bg="#060e16",
                          highlightbackground=BORDER, highlightthickness=1)
        log_bg.pack(fill=tk.BOTH, expand=True)

        self._log_text = tk.Text(
            log_bg, bg="#060e16", fg=TEXT_MAIN,
            font=MONO_FONT, relief=tk.FLAT,
            state=tk.DISABLED, wrap=tk.WORD,
            insertbackground=ACCENT_BLUE,
            selectbackground=BORDER,
        )
        scrollbar = tk.Scrollbar(log_bg, command=self._log_text.yview,
                                 bg=DARK_BG, troughcolor=DARK_BG,
                                 activebackground=BORDER)
        self._log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        # configure log color tags
        for tag, color in LOG_COLORS.items():
            self._log_text.tag_configure(tag, foreground=color)
        self._log_text.tag_configure("ts", foreground="#1e3a50")

    def _build_stats_tab(self, nb):
        frame = tk.Frame(nb, bg=DARK_BG)
        nb.add(frame, text="  📊  Stats  ")

        # summary row
        self._stat_summary = tk.Frame(frame, bg=DARK_BG)
        self._stat_summary.pack(fill=tk.X, padx=18, pady=16)

        # categories grid
        tk.Label(frame, text="BREAKDOWN BY CATEGORY",
                 font=SMALL_FONT, bg=DARK_BG, fg=TEXT_DIM
                 ).pack(anchor="w", padx=18)

        self._stats_container = tk.Frame(frame, bg=DARK_BG)
        self._stats_container.pack(fill=tk.BOTH, expand=True, padx=18, pady=10)

        self._draw_stats({})

    def _build_sidebar(self, parent):
        sep = tk.Frame(parent, bg=BORDER, width=1)
        sep.pack(side=tk.LEFT, fill=tk.Y)

        sb = tk.Frame(parent, bg=SIDEBAR_BG, width=260)
        sb.pack(side=tk.LEFT, fill=tk.Y)
        sb.pack_propagate(False)

        pad = {"padx": 16, "pady": (14, 0)}

        # ── Organize ──
        tk.Label(sb, text="⚡  ACTIONS", font=SMALL_FONT,
                 bg=SIDEBAR_BG, fg=TEXT_DIM).pack(anchor="w", **pad)

        self._organize_btn = self._make_button(
            sb, "▶  Run Organizer", ACCENT_GREEN, self._run_organizer, fill=True
        )
        self._organize_btn.pack(fill=tk.X, padx=16, pady=(8, 4))

        # ── Real-time toggle ──
        rt_frame = tk.Frame(sb, bg=SIDEBAR_BG, pady=6)
        rt_frame.pack(fill=tk.X, padx=16)
        self._rt_btn = tk.Checkbutton(
            rt_frame,
            text="  📡  Real-Time Monitor",
            variable=self._realtime,
            command=self._toggle_realtime,
            bg=SIDEBAR_BG, fg=TEXT_MAIN,
            selectcolor="#0d2030",
            activebackground=SIDEBAR_BG,
            activeforeground=ACCENT_GREEN,
            font=MONO_FONT, anchor="w",
            indicatoron=True,
        )
        self._rt_btn.pack(fill=tk.X)

        self._rt_status = tk.Label(
            sb, text="New files auto-sorted when ON",
            font=SMALL_FONT, bg=SIDEBAR_BG, fg=TEXT_DIM, wraplength=220, justify=tk.LEFT,
        )
        self._rt_status.pack(anchor="w", padx=16, pady=(0, 4))

        self._sep(sb)

        # ── Category legend ──
        tk.Label(sb, text="🗂  CATEGORIES", font=SMALL_FONT,
                 bg=SIDEBAR_BG, fg=TEXT_DIM).pack(anchor="w", **pad)

        leg = tk.Frame(sb, bg=SIDEBAR_BG)
        leg.pack(fill=tk.X, padx=16, pady=(8, 0))
        for cat, info in CATEGORIES.items():
            row = tk.Frame(leg, bg=SIDEBAR_BG)
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=info["icon"], bg=SIDEBAR_BG,
                     font=SMALL_FONT).pack(side=tk.LEFT)
            tk.Label(row, text=f"  {cat}", bg=SIDEBAR_BG, fg=info["color"],
                     font=MONO_BOLD, width=10, anchor="w").pack(side=tk.LEFT)
            exts = list(info["extensions"])[:3]
            ext_str = "  " + ", ".join(exts) + ("..." if len(info["extensions"]) > 3 else "")
            tk.Label(row, text=ext_str, bg=SIDEBAR_BG, fg=TEXT_DIM,
                     font=SMALL_FONT, anchor="w").pack(side=tk.LEFT)

        self._sep(sb)

        # ── About ──
        tk.Label(sb, text="ℹ  INFO", font=SMALL_FONT,
                 bg=SIDEBAR_BG, fg=TEXT_DIM).pack(anchor="w", **pad)
        info_text = (
            "Modules: Scanner · Identifier\n"
            "Categorizer · Folder Mgr\n"
            "File Mover · RT Monitor\n"
            "On-Demand · Error Handler\n\n"
            "Tech: Python · os · shutil\n"
            "       threading · tkinter"
        )
        tk.Label(sb, text=info_text, font=SMALL_FONT,
                 bg=SIDEBAR_BG, fg=TEXT_DIM, justify=tk.LEFT
                 ).pack(anchor="w", padx=16, pady=(8, 0))

    # ── HELPERS ─────────────────────────────────────────────────────

    def _sep(self, parent):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill=tk.X, padx=0, pady=12)

    def _make_button(self, parent, text, color, cmd, width=None, fill=False):
        btn = tk.Button(
            parent, text=text, command=cmd,
            bg="#0d1a26", fg=color,
            activebackground=BORDER, activeforeground=color,
            relief=tk.FLAT, font=MONO_BOLD,
            highlightthickness=1, highlightbackground=color,
            pady=8, cursor="hand2",
        )
        if width:
            btn.config(width=width)
        return btn

    # ── ACTIONS ─────────────────────────────────────────────────────

    def _browse(self):
        path = filedialog.askdirectory(title="Select Directory to Organize")
        if path:
            self._directory.set(path)
            self._log(f"📂 Directory selected: {path}", "info")
            self._refresh_stats(path)

    def _run_organizer(self):
        directory = self._directory.get().strip()
        if not directory:
            messagebox.showwarning("No Directory", "Please select a directory first.")
            return
        if not os.path.isdir(directory):
            messagebox.showerror("Invalid Directory", f"'{directory}' is not a valid folder.")
            return

        self._organize_btn.config(state=tk.DISABLED, text="⟳  Sorting...")
        self._progress.set(0)
        self._update_progress(0, 1)

        def _worker():
            self.organizer.organize(
                directory,
                progress_cb=lambda done, total: self.after(
                    0, self._update_progress, done, total
                ),
            )
            self.after(0, lambda: self._organize_btn.config(
                state=tk.NORMAL, text="▶  Run Organizer"
            ))

        threading.Thread(target=_worker, daemon=True).start()

    def _toggle_realtime(self):
        directory = self._directory.get().strip()
        if self._realtime.get():
            if not directory or not os.path.isdir(directory):
                messagebox.showwarning("No Directory", "Select a valid directory first.")
                self._realtime.set(False)
                return
            self.organizer.start_monitor(directory)
            self._rt_status.config(text="● Monitoring active", fg=ACCENT_GREEN)
        else:
            self.organizer.stop_monitor()
            self._rt_status.config(text="New files auto-sorted when ON", fg=TEXT_DIM)

    def _update_progress(self, done, total):
        pct = done / total if total else 0
        self._prog_fill.place(relwidth=pct)
        self._pct_label.config(text=f"{int(pct * 100)}%")

    # ── LOG ─────────────────────────────────────────────────────────

    def _log(self, message: str, level: str = "info"):
        def _append():
            ts = datetime.now().strftime("%H:%M:%S")
            self._log_text.config(state=tk.NORMAL)
            self._log_text.insert(tk.END, f"[{ts}] ", "ts")
            self._log_text.insert(tk.END, message + "\n", level)
            self._log_text.config(state=tk.DISABLED)
            self._log_text.see(tk.END)
        self.after(0, _append)

    # ── STATS ────────────────────────────────────────────────────────

    def _refresh_stats(self, directory: str):
        """Count files inside each category subfolder and redraw stats."""
        counts = {}
        total = 0
        try:
            for cat in CATEGORIES:
                folder = os.path.join(directory, cat)
                if os.path.isdir(folder):
                    n = len([f for f in os.scandir(folder) if f.is_file()])
                    counts[cat] = n
                    total += n
                else:
                    counts[cat] = 0
        except Exception:
            pass
        self.after(0, self._draw_stats, counts, total)

    def _draw_stats(self, counts: dict, total: int = 0):
        # clear
        for w in self._stat_summary.winfo_children():
            w.destroy()
        for w in self._stats_container.winfo_children():
            w.destroy()

        # summary cards
        for label, value, color in [
            ("Total Sorted", total, ACCENT_BLUE),
            ("Categories Used", sum(1 for v in counts.values() if v > 0), "#e040fb"),
        ]:
            card = tk.Frame(self._stat_summary, bg=PANEL_BG,
                            highlightbackground=BORDER, highlightthickness=1)
            card.pack(side=tk.LEFT, padx=(0, 12), ipadx=20, ipady=10)
            tk.Label(card, text=str(value), font=("Courier New", 24, "bold"),
                     bg=PANEL_BG, fg=color).pack()
            tk.Label(card, text=label, font=SMALL_FONT,
                     bg=PANEL_BG, fg=TEXT_DIM).pack()

        # category bars
        for cat, info in CATEGORIES.items():
            n = counts.get(cat, 0)
            pct = n / total if total else 0

            row = tk.Frame(self._stats_container, bg=DARK_BG)
            row.pack(fill=tk.X, pady=5)

            tk.Label(row, text=f"{info['icon']}  {cat}",
                     font=MONO_BOLD, bg=DARK_BG, fg=info["color"],
                     width=16, anchor="w").pack(side=tk.LEFT)

            bar_bg = tk.Frame(row, bg=BORDER, height=14, width=300)
            bar_bg.pack(side=tk.LEFT, padx=8)
            bar_bg.pack_propagate(False)
            if pct > 0:
                fill_w = max(int(300 * pct), 6)
                tk.Frame(bar_bg, bg=info["color"], width=fill_w, height=14
                         ).pack(side=tk.LEFT)

            tk.Label(row, text=f"{n} file{'s' if n != 1 else ''}",
                     font=SMALL_FONT, bg=DARK_BG, fg=info["color"],
                     anchor="w", width=10).pack(side=tk.LEFT)

    # ── CLOSE ───────────────────────────────────────────────────────
    def on_close(self):
        self.organizer.stop_monitor()
        self.destroy()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = SmartFileOrganizerApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()

