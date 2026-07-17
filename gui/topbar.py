"""
topbar.py
=========
The persistent top bar shown above the page content: app logo/name,
live clock, robot connection status, camera status, and a compact
emergency indicator that lights up red when an e-stop is active.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import (
    APP_NAME, PALETTE, SIZING, TYPOGRAPHY,
    ConnectionStatus, CONNECTION_STATUS_COLOR, CONNECTION_STATUS_LABEL,
    CameraStatus, CAMERA_STATUS_COLOR, RobotState, ROBOT_STATE_COLOR, ROBOT_STATE_LABEL,
)
from utils.helpers import now_time_only
from gui.widgets.status import ConnectionBadge, StatusPill


class TopBar(ctk.CTkFrame):
    """Fixed-height bar spanning the top of the main window."""

    def __init__(self, master, **kwargs):
        defaults = dict(
            fg_color=PALETTE.bg_surface,
            height=SIZING.topbar_height,
            corner_radius=0,
        )
        defaults.update(kwargs)
        super().__init__(master, **defaults)
        self.grid_propagate(False)
        self.grid_columnconfigure(2, weight=1)

        # --- Logo / app name ---
        logo_frame = ctk.CTkFrame(self, fg_color="transparent")
        logo_frame.grid(row=0, column=0, sticky="w", padx=SIZING.space_lg)

        logo_dot = ctk.CTkLabel(logo_frame, text="◆", text_color=PALETTE.accent,
                                 font=ctk.CTkFont(size=TYPOGRAPHY.size_h2))
        logo_dot.pack(side="left", padx=(0, SIZING.space_xs))

        logo_text = ctk.CTkLabel(
            logo_frame, text=APP_NAME,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_h3,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary,
        )
        logo_text.pack(side="left")

        # --- Robot state pill ---
        self.robot_state_pill = StatusPill(
            self, text=ROBOT_STATE_LABEL[RobotState.IDLE],
            color=ROBOT_STATE_COLOR[RobotState.IDLE],
        )
        self.robot_state_pill.grid(row=0, column=1, sticky="w", padx=SIZING.space_md)

        # --- Right-side status cluster ---
        status_cluster = ctk.CTkFrame(self, fg_color="transparent")
        status_cluster.grid(row=0, column=3, sticky="e", padx=SIZING.space_lg)

        self.connection_badge = ConnectionBadge(
            status_cluster, label="Robot",
            status_text=CONNECTION_STATUS_LABEL[ConnectionStatus.DISCONNECTED],
            color=CONNECTION_STATUS_COLOR[ConnectionStatus.DISCONNECTED],
        )
        self.connection_badge.pack(side="left", padx=SIZING.space_md)

        self.camera_badge = ConnectionBadge(
            status_cluster, label="Camera",
            status_text="Offline", color=CAMERA_STATUS_COLOR[CameraStatus.OFFLINE],
        )
        self.camera_badge.pack(side="left", padx=SIZING.space_md)

        self.emergency_indicator = ctk.CTkLabel(
            status_cluster, text="●  E-STOP",
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_muted,
        )
        self.emergency_indicator.pack(side="left", padx=SIZING.space_md)

        self.clock_label = ctk.CTkLabel(
            status_cluster, text=now_time_only(),
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_body),
            text_color=PALETTE.text_secondary,
        )
        self.clock_label.pack(side="left", padx=(SIZING.space_md, 0))

        self._tick_clock()

    # ---------------------------------------------------------
    # Live updates
    # ---------------------------------------------------------

    def _tick_clock(self) -> None:
        if not self.winfo_exists():
            return
        self.clock_label.configure(text=now_time_only())
        self.after(1000, self._tick_clock)

    def update_connection(self, status: ConnectionStatus) -> None:
        self.connection_badge.update(CONNECTION_STATUS_LABEL[status], CONNECTION_STATUS_COLOR[status])

    def update_camera(self, status: CameraStatus, label: str = "") -> None:
        text = label or status.value.capitalize()
        self.camera_badge.update(text, CAMERA_STATUS_COLOR[status])

    def update_robot_state(self, state: RobotState) -> None:
        self.robot_state_pill.update(ROBOT_STATE_LABEL[state], ROBOT_STATE_COLOR[state])

    def set_emergency_active(self, active: bool) -> None:
        color = PALETTE.emergency if active else PALETTE.text_muted
        self.emergency_indicator.configure(text_color=color)
