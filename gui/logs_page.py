"""
logs_page.py
============
Live console view of the application's log stream (from
utils.logger.gui_log_queue), plus a search/filter box and an export
button that copies the CSV command log to the exports folder.
"""

from __future__ import annotations

import logging

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, LOG_LEVEL_COLOR, LogLevel, LOGGING_DEFAULTS
from utils.logger import drain_gui_log_queue
from utils.csv_logger import CsvLogger
from gui.widgets.cards import InfoCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton
from gui.widgets.dialogs import ToastNotification


class LogsPage(ctk.CTkFrame):
    """Live-updating console with search and export."""

    POLL_INTERVAL_MS = 250

    def __init__(self, master, csv_logger: CsvLogger, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.csv_logger = csv_logger
        self._all_lines: list[tuple[str, str]] = []  # (level, formatted_line)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_toolbar()
        self._build_console()

        self._poll_logs()

    def _build_toolbar(self) -> None:
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, SIZING.space_sm))
        toolbar.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            toolbar, placeholder_text="Search logs…", fg_color=PALETTE.bg_input,
            border_color=PALETTE.border,
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, SIZING.space_sm))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._render_console())

        SecondaryButton(toolbar, text="Clear View", command=self._clear_view, width=120).grid(row=0, column=1, padx=(0, SIZING.space_sm))
        PrimaryButton(toolbar, text="Export CSV Log", command=self._export_log, width=150).grid(row=0, column=2)

    def _build_console(self) -> None:
        card = InfoCard(self, title="Live Console")
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)

        self.console = ctk.CTkTextbox(
            card.body, fg_color=PALETTE.bg_base, text_color=PALETTE.text_primary,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_mono),
            wrap="none", activate_scrollbars=True,
        )
        self.console.pack(fill="both", expand=True)
        self.console.configure(state="disabled")

        for level in LogLevel:
            self.console.tag_config(level.value, foreground=LOG_LEVEL_COLOR[level])

    # ---------------------------------------------------------
    # Live polling
    # ---------------------------------------------------------

    def _poll_logs(self) -> None:
        if not self.winfo_exists():
            return
        records = drain_gui_log_queue(max_items=100)
        if records:
            for record in records:
                line = f"{record.asctime if hasattr(record, 'asctime') else ''} | {record.levelname:<8} | {record.name:<18} | {record.getMessage()}"
                self._all_lines.append((record.levelname, line))
            if len(self._all_lines) > LOGGING_DEFAULTS.max_console_lines:
                self._all_lines = self._all_lines[-LOGGING_DEFAULTS.max_console_lines:]
            self._render_console()
        self.after(self.POLL_INTERVAL_MS, self._poll_logs)

    def _render_console(self) -> None:
        keyword = self.search_entry.get().strip().lower()
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        for level, line in self._all_lines:
            if keyword and keyword not in line.lower():
                continue
            tag = level if level in {l.value for l in LogLevel} else LogLevel.INFO.value
            self.console.insert("end", line + "\n", tag)
        self.console.see("end")
        self.console.configure(state="disabled")

    def _clear_view(self) -> None:
        self._all_lines.clear()
        self._render_console()

    def _export_log(self) -> None:
        path = self.csv_logger.export()
        ToastNotification(self.winfo_toplevel(), f"Log exported: {path.name}", color=PALETTE.success)
