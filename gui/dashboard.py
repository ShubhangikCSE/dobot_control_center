"""
dashboard.py
============
Landing page summarizing the whole system at a glance: connection and
camera status, current coordinates, speed/rotation gauges, a live feed
thumbnail, system health, and a recent-commands feed. Subscribes to the
RobotController and CameraManager so every card updates reactively.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import (
    PALETTE, SIZING, TYPOGRAPHY,
    ConnectionStatus, CONNECTION_STATUS_COLOR, CONNECTION_STATUS_LABEL,
    CameraStatus, CAMERA_STATUS_COLOR,
    RobotState, ROBOT_STATE_COLOR, ROBOT_STATE_LABEL,
    HEALTH_THRESHOLDS,
)
from gui.widgets.cards import StatCard, StatusCard, InfoCard
from gui.widgets.status import ProgressGauge
from robot.robot_controller import RobotController, RobotSnapshot
from camera.camera import CameraManager
from camera.vision import frame_to_ctk_image, blank_frame


class DashboardPage(ctk.CTkScrollableFrame):
    """Reactive overview page built from RobotController + CameraManager state."""

    def __init__(self, master, robot: RobotController, camera: CameraManager, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.robot = robot
        self.camera = camera

        for col in range(4):
            self.grid_columnconfigure(col, weight=1, uniform="dash")

        self._build_top_row()
        self._build_middle_row()
        self._build_bottom_row()

        self.robot.subscribe(self._on_robot_update)
        self.camera.on_frame(self._on_camera_frame)
        self.camera.on_status_change(self._on_camera_status)

        self._on_robot_update(self.robot.snapshot)

    # ---------------------------------------------------------
    # Layout
    # ---------------------------------------------------------

    def _build_top_row(self) -> None:
        self.connection_card = StatusCard(
            self, title="Robot Connection",
            status_text=CONNECTION_STATUS_LABEL[ConnectionStatus.DISCONNECTED],
            status_color=CONNECTION_STATUS_COLOR[ConnectionStatus.DISCONNECTED],
            subtitle="No port selected",
        )
        self.connection_card.grid(row=0, column=0, sticky="nsew", padx=(0, SIZING.space_sm), pady=(0, SIZING.space_sm))

        self.robot_status_card = StatusCard(
            self, title="Robot State",
            status_text=ROBOT_STATE_LABEL[RobotState.IDLE],
            status_color=ROBOT_STATE_COLOR[RobotState.IDLE],
            subtitle="Awaiting commands",
        )
        self.robot_status_card.grid(row=0, column=1, sticky="nsew", padx=SIZING.space_sm, pady=(0, SIZING.space_sm))

        self.camera_card = StatusCard(
            self, title="Camera",
            status_text="Offline", status_color=CAMERA_STATUS_COLOR[CameraStatus.OFFLINE],
            subtitle="0.0 FPS",
        )
        self.camera_card.grid(row=0, column=2, sticky="nsew", padx=SIZING.space_sm, pady=(0, SIZING.space_sm))

        self.queue_card = StatCard(self, title="Command Queue", value="0", unit="pending", icon_text="⏱")
        self.queue_card.grid(row=0, column=3, sticky="nsew", padx=(SIZING.space_sm, 0), pady=(0, SIZING.space_sm))

    def _build_middle_row(self) -> None:
        # Coordinates card spans 2 columns
        self.coords_card = InfoCard(self, title="Current Coordinates")
        self.coords_card.grid(row=1, column=0, columnspan=2, sticky="nsew",
                               padx=(0, SIZING.space_sm), pady=SIZING.space_sm)
        self.coords_card.body.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._coord_labels: dict[str, ctk.CTkLabel] = {}
        for i, axis in enumerate(("X", "Y", "Z", "R")):
            cell = ctk.CTkFrame(self.coords_card.body, fg_color=PALETTE.bg_input, corner_radius=SIZING.radius_sm)
            cell.grid(row=0, column=i, sticky="nsew", padx=4, pady=4)
            ctk.CTkLabel(cell, text=axis, text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(pady=(8, 0))
            value_label = ctk.CTkLabel(cell, text="0.00", text_color=PALETTE.accent,
                                        font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono,
                                                          size=TYPOGRAPHY.size_h3, weight="bold"))
            value_label.pack(pady=(0, 8))
            self._coord_labels[axis] = value_label

        # Live feed thumbnail
        self.feed_card = InfoCard(self, title="Live Feed")
        self.feed_card.grid(row=1, column=2, columnspan=2, sticky="nsew",
                             padx=(SIZING.space_sm, 0), pady=SIZING.space_sm)
        self.feed_label = ctk.CTkLabel(self.feed_card.body, text="", fg_color=PALETTE.bg_base)
        self.feed_label.pack(fill="both", expand=True)
        self._set_placeholder_frame()

    def _build_bottom_row(self) -> None:
        # System health + gauges
        self.health_card = InfoCard(self, title="System Health & Motion")
        self.health_card.grid(row=2, column=0, columnspan=2, sticky="nsew",
                               padx=(0, SIZING.space_sm), pady=SIZING.space_sm)

        self.speed_gauge = ProgressGauge(self.health_card.body, "Speed", 0, PALETTE.accent)
        self.speed_gauge.pack(fill="x", pady=(0, SIZING.space_sm))
        self.rotation_gauge = ProgressGauge(self.health_card.body, "Rotation", 50, PALETTE.chart_line_2)
        self.rotation_gauge.pack(fill="x", pady=(0, SIZING.space_sm))
        self.temp_gauge = ProgressGauge(self.health_card.body, "Temperature", 30, PALETTE.chart_line_3)
        self.temp_gauge.pack(fill="x")

        # Recent commands feed
        self.recent_card = InfoCard(self, title="Recent Commands")
        self.recent_card.grid(row=2, column=2, columnspan=2, sticky="nsew",
                               padx=(SIZING.space_sm, 0), pady=SIZING.space_sm)
        self.recent_list = ctk.CTkScrollableFrame(self.recent_card.body, fg_color="transparent", height=140)
        self.recent_list.pack(fill="both", expand=True)
        self._empty_label = ctk.CTkLabel(self.recent_list, text="No commands yet",
                                          text_color=PALETTE.text_muted,
                                          font=ctk.CTkFont(size=TYPOGRAPHY.size_small))
        self._empty_label.pack(pady=SIZING.space_md)

    # ---------------------------------------------------------
    # Reactive updates
    # ---------------------------------------------------------

    def _on_robot_update(self, snapshot: RobotSnapshot) -> None:
        if not self.winfo_exists():
            return

        self.connection_card.update_status(
            CONNECTION_STATUS_LABEL[snapshot.connection_status],
            CONNECTION_STATUS_COLOR[snapshot.connection_status],
            subtitle=snapshot.port or "No port selected",
        )
        self.robot_status_card.update_status(
            ROBOT_STATE_LABEL[snapshot.robot_state],
            ROBOT_STATE_COLOR[snapshot.robot_state],
            subtitle=f"Speed {snapshot.speed_percent}% · Accel {snapshot.acceleration_percent}%",
        )
        self.queue_card.update_value(str(snapshot.queue_length))

        self._coord_labels["X"].configure(text=f"{snapshot.x:.2f}")
        self._coord_labels["Y"].configure(text=f"{snapshot.y:.2f}")
        self._coord_labels["Z"].configure(text=f"{snapshot.z:.2f}")
        self._coord_labels["R"].configure(text=f"{snapshot.r:.2f}")

        self.speed_gauge.update_value(snapshot.speed_percent)
        rotation_pct = (snapshot.rotation_deg + 180) / 360 * 100
        self.rotation_gauge.update_value(rotation_pct)

        temp_pct = min(100.0, (snapshot.temperature_c / HEALTH_THRESHOLDS.temperature_critical_c) * 100)
        temp_color = PALETTE.error if snapshot.temperature_c >= HEALTH_THRESHOLDS.temperature_warn_c else PALETTE.chart_line_3
        self.temp_gauge.bar.configure(progress_color=temp_color)
        self.temp_gauge.update_value(temp_pct)

        self._refresh_recent_commands()

    def _refresh_recent_commands(self) -> None:
        entries = self.robot.history(limit=6)
        if not entries:
            return
        if self._empty_label.winfo_exists():
            self._empty_label.pack_forget()

        for widget in self.recent_list.winfo_children():
            widget.destroy()

        from utils.constants import COMMAND_STATUS_COLOR
        for entry in reversed(entries):
            row = ctk.CTkFrame(self.recent_list, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text="●", text_color=COMMAND_STATUS_COLOR[entry.status],
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(row, text=f"{entry.command} {entry.parameters}".strip(),
                         text_color=PALETTE.text_primary,
                         font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_small),
                         anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(row, text=entry.timestamp.split(" ")[-1], text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_caption)).pack(side="right")

    def _on_camera_status(self, status: CameraStatus, message: str) -> None:
        if not self.winfo_exists():
            return
        subtitle = f"{self.camera.fps:.1f} FPS" if status == CameraStatus.LIVE else message
        self.camera_card.update_status(status.value.capitalize(), CAMERA_STATUS_COLOR[status], subtitle=subtitle)

    def _on_camera_frame(self, frame) -> None:
        if not self.winfo_exists():
            return
        try:
            image = frame_to_ctk_image(frame, size=(360, 220))
            self.feed_label.configure(image=image, text="")
        except Exception:
            pass

    def _set_placeholder_frame(self) -> None:
        try:
            image = frame_to_ctk_image(blank_frame(360, 220), size=(360, 220))
            self.feed_label.configure(image=image)
        except Exception:
            self.feed_label.configure(text="No camera signal", text_color=PALETTE.text_muted)
