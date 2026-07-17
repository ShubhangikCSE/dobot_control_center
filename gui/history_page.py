"""
history_page.py
================
Full command history table (timestamp, command, parameters, status,
duration) with Undo/Redo controls wired to RobotController's history
cursor, and a Clear History action.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, COMMAND_STATUS_COLOR
from gui.widgets.cards import InfoCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton, DangerButton
from gui.widgets.dialogs import ConfirmDialog, ToastNotification
from robot.robot_controller import RobotController, RobotSnapshot


class HistoryPage(ctk.CTkFrame):
    """Reactive, scrollable command history table."""

    def __init__(self, master, robot: RobotController, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.robot = robot
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_toolbar()
        self._build_table()

        self.robot.subscribe(self._on_robot_update)
        self._render_rows()

    def _build_toolbar(self) -> None:
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, SIZING.space_sm))

        SecondaryButton(toolbar, text="↶ Undo", command=self._undo, width=110).pack(side="left", padx=(0, SIZING.space_sm))
        SecondaryButton(toolbar, text="↷ Redo", command=self._redo, width=110).pack(side="left", padx=(0, SIZING.space_sm))
        PrimaryButton(toolbar, text="Export CSV", command=self._export, width=130).pack(side="left", padx=(0, SIZING.space_sm))
        DangerButton(toolbar, text="Clear History", command=self._confirm_clear, width=140).pack(side="left")

    def _build_table(self) -> None:
        card = InfoCard(self, title="Command History")
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(card.body, fg_color="transparent")
        header.pack(fill="x")
        for text, width in [("Time", 140), ("Command", 160), ("Parameters", 220), ("Status", 100), ("Duration", 90)]:
            ctk.CTkLabel(header, text=text, width=width, anchor="w", text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_caption, weight="bold")).pack(side="left")

        self.rows_frame = ctk.CTkScrollableFrame(card.body, fg_color="transparent")
        self.rows_frame.pack(fill="both", expand=True, pady=(SIZING.space_xs, 0))

    def _render_rows(self) -> None:
        for widget in self.rows_frame.winfo_children():
            widget.destroy()

        entries = self.robot.history()
        if not entries:
            ctk.CTkLabel(self.rows_frame, text="No commands recorded yet", text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(pady=SIZING.space_md)
            return

        for entry in reversed(entries):
            row = ctk.CTkFrame(self.rows_frame, fg_color=PALETTE.bg_card, corner_radius=SIZING.radius_sm)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=entry.timestamp, width=140, anchor="w", text_color=PALETTE.text_secondary,
                         font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_small)).pack(side="left", padx=4, pady=6)
            ctk.CTkLabel(row, text=entry.command, width=160, anchor="w", text_color=PALETTE.text_primary,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small, weight="bold")).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=entry.parameters, width=220, anchor="w", text_color=PALETTE.text_secondary,
                         font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_small)).pack(side="left", padx=4)

            status_frame = ctk.CTkFrame(row, fg_color="transparent", width=100)
            status_frame.pack(side="left", padx=4)
            ctk.CTkLabel(status_frame, text=f"● {entry.status.value.capitalize()}",
                         text_color=COMMAND_STATUS_COLOR[entry.status],
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack()

            ctk.CTkLabel(row, text=f"{entry.duration_ms:.0f} ms", width=90, anchor="w",
                         text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(side="left", padx=4)

    def _on_robot_update(self, _snapshot: RobotSnapshot) -> None:
        if self.winfo_exists():
            self._render_rows()

    def _undo(self) -> None:
        entry = self.robot.undo()
        if entry:
            ToastNotification(self.winfo_toplevel(), f"Undid: {entry.command}", color=PALETTE.warning)

    def _redo(self) -> None:
        entry = self.robot.redo()
        if entry:
            ToastNotification(self.winfo_toplevel(), f"Redid: {entry.command}", color=PALETTE.info)

    def _export(self) -> None:
        path = self.robot.export_history_csv()
        ToastNotification(self.winfo_toplevel(), f"History exported: {path.name}", color=PALETTE.success)

    def _confirm_clear(self) -> None:
        ConfirmDialog(
            self, title="Clear History", message="This will permanently erase all command history. Continue?",
            on_confirm=self._do_clear, confirm_text="Clear", danger=True,
        )

    def _do_clear(self) -> None:
        self.robot.clear_history()
        self._render_rows()
