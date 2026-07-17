"""
calibration_page.py
====================
Guides the operator through camera calibration: click points on the live
feed, enter the corresponding robot X/Y coordinates, collect at least
four point pairs, then solve the homography via CalibrationManager.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, CAMERA_DEFAULTS
from gui.widgets.cards import InfoCard, StatCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton, DangerButton
from gui.widgets.dialogs import ToastNotification, ConfirmDialog
from camera.camera import CameraManager
from camera.calibration import CalibrationManager
from camera.vision import frame_to_ctk_image, draw_crosshair, blank_frame


class CalibrationPage(ctk.CTkFrame):
    """Interactive click-to-calibrate workflow for pixel -> robot mapping."""

    def __init__(self, master, camera: CameraManager, calibration: CalibrationManager, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.camera = camera
        self.calibration = calibration
        self._pending_pixel: tuple[int, int] | None = None
        self._latest_frame = None

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        self._build_feed_panel()
        self._build_form_panel()

        self.camera.on_frame(self._on_frame)
        self._render_placeholder()
        self._refresh_point_count()

    def _build_feed_panel(self) -> None:
        card = InfoCard(self, title="Click a point on the feed to begin calibration")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, SIZING.space_sm))

        self.feed_label = ctk.CTkLabel(card.body, text="", fg_color=PALETTE.bg_base)
        self.feed_label.pack(fill="both", expand=True)
        self.feed_label.bind("<Button-1>", self._on_feed_click)

    def _build_form_panel(self) -> None:
        self.count_card = StatCard(self, title="Calibration Points", value="0", unit="/ 4 min", icon_text="🎯")
        self.count_card.grid(row=0, column=1, sticky="new", padx=(SIZING.space_sm, 0), pady=(0, SIZING.space_sm))

        card = InfoCard(self, title="Add Reference Point")
        card.grid(row=1, column=1, sticky="nsew", padx=(SIZING.space_sm, 0), pady=(SIZING.space_sm, 0))

        self.pixel_label = ctk.CTkLabel(card.body, text="Pixel: — click the feed —",
                                         text_color=PALETTE.text_secondary,
                                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small))
        self.pixel_label.pack(anchor="w", pady=(0, SIZING.space_sm))

        row = ctk.CTkFrame(card.body, fg_color="transparent")
        row.pack(fill="x", pady=(0, SIZING.space_sm))
        ctk.CTkLabel(row, text="Robot X (mm)", text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).grid(row=0, column=0, sticky="w")
        self.robot_x_entry = ctk.CTkEntry(row, fg_color=PALETTE.bg_input, border_color=PALETTE.border, width=100)
        self.robot_x_entry.grid(row=1, column=0, padx=(0, SIZING.space_sm))

        ctk.CTkLabel(row, text="Robot Y (mm)", text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).grid(row=0, column=1, sticky="w")
        self.robot_y_entry = ctk.CTkEntry(row, fg_color=PALETTE.bg_input, border_color=PALETTE.border, width=100)
        self.robot_y_entry.grid(row=1, column=1)

        PrimaryButton(card.body, text="Add Point", command=self._add_point, width=140).pack(anchor="w", pady=(0, SIZING.space_md))

        btn_row = ctk.CTkFrame(card.body, fg_color="transparent")
        btn_row.pack(fill="x")
        SecondaryButton(btn_row, text="Solve Calibration", command=self._solve, width=160).pack(side="left", padx=(0, SIZING.space_sm))
        DangerButton(btn_row, text="Reset Points", command=self._confirm_reset, width=130).pack(side="left")

        self.status_label = ctk.CTkLabel(card.body, text="Not calibrated", text_color=PALETTE.warning,
                                          font=ctk.CTkFont(size=TYPOGRAPHY.size_small, weight="bold"))
        self.status_label.pack(anchor="w", pady=(SIZING.space_md, 0))

    # ---------------------------------------------------------
    # Feed interaction
    # ---------------------------------------------------------

    def _on_frame(self, frame) -> None:
        if not self.winfo_exists():
            return
        self._latest_frame = frame
        display = frame.copy()
        if self._pending_pixel:
            display = draw_crosshair(display, *self._pending_pixel)
        try:
            image = frame_to_ctk_image(display, size=(CAMERA_DEFAULTS.frame_width, CAMERA_DEFAULTS.frame_height))
            self.feed_label.configure(image=image, text="")
        except Exception:
            pass

    def _render_placeholder(self) -> None:
        try:
            image = frame_to_ctk_image(blank_frame(), size=(CAMERA_DEFAULTS.frame_width, CAMERA_DEFAULTS.frame_height))
            self.feed_label.configure(image=image)
        except Exception:
            self.feed_label.configure(text="No camera signal", text_color=PALETTE.text_muted)

    def _on_feed_click(self, event) -> None:
        if self._latest_frame is None:
            ToastNotification(self.winfo_toplevel(), "Start the camera first (Camera page)", color=PALETTE.warning)
            return
        self._pending_pixel = (event.x, event.y)
        self.pixel_label.configure(text=f"Pixel: ({event.x}, {event.y}) — enter robot X/Y and Add Point")

    # ---------------------------------------------------------
    # Actions
    # ---------------------------------------------------------

    def _add_point(self) -> None:
        if not self._pending_pixel:
            ToastNotification(self.winfo_toplevel(), "Click a point on the feed first", color=PALETTE.warning)
            return
        try:
            rx = float(self.robot_x_entry.get())
            ry = float(self.robot_y_entry.get())
        except ValueError:
            ToastNotification(self.winfo_toplevel(), "Enter valid numeric robot coordinates", color=PALETTE.error)
            return

        px, py = self._pending_pixel
        self.calibration.add_point(px, py, rx, ry)
        self._pending_pixel = None
        self.pixel_label.configure(text="Pixel: — click the feed —")
        self.robot_x_entry.delete(0, "end")
        self.robot_y_entry.delete(0, "end")
        self._refresh_point_count()
        ToastNotification(self.winfo_toplevel(), "Calibration point added", color=PALETTE.success)

    def _solve(self) -> None:
        if self.calibration.compute_homography():
            self.status_label.configure(text="Calibrated ✓", text_color=PALETTE.success)
            ToastNotification(self.winfo_toplevel(), "Calibration solved successfully", color=PALETTE.success)
        else:
            self.status_label.configure(text="Calibration failed — add more points", text_color=PALETTE.error)
            ToastNotification(self.winfo_toplevel(), "Need at least 4 well-spread points", color=PALETTE.error)

    def _confirm_reset(self) -> None:
        ConfirmDialog(
            self, title="Reset Calibration", message="This clears all collected calibration points. Continue?",
            on_confirm=self._do_reset, confirm_text="Reset", danger=True,
        )

    def _do_reset(self) -> None:
        self.calibration.clear_points()
        self._refresh_point_count()
        self.status_label.configure(text="Not calibrated", text_color=PALETTE.warning)

    def _refresh_point_count(self) -> None:
        self.count_card.update_value(str(len(self.calibration.data.points)))
