"""
robot_page.py
=============
The primary control surface: serial connection management, a jog pad for
X/Y/Z/R movement, action buttons (Home/Pick/Place/Reset/Stop/E-Stop),
speed/acceleration/rotation/grip sliders, and a live joint/coordinate/
health readout. Keyboard shortcuts from constants.KEYBOARD_SHORTCUTS are
bound while this page is visible.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import (
    PALETTE, SIZING, TYPOGRAPHY, MOTION_LIMITS, SERIAL_DEFAULTS,
    Axis, ConnectionStatus, CONNECTION_STATUS_COLOR, CONNECTION_STATUS_LABEL,
    RobotState, ROBOT_STATE_COLOR, ROBOT_STATE_LABEL, KEYBOARD_SHORTCUTS,
)
from gui.widgets.cards import InfoCard, StatusCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton, DangerButton, EmergencyStopButton
from gui.widgets.dialogs import ConfirmDialog, ErrorDialog
from robot.robot_controller import RobotController, RobotSnapshot

_AXIS_KEYMAP = {v: k for k, v in {
    "w": Axis.Y_POS, "s": Axis.Y_NEG, "a": Axis.X_NEG, "d": Axis.X_POS,
    "q": Axis.Z_POS, "e": Axis.Z_NEG, "z": Axis.R_NEG, "c": Axis.R_POS,
}.items()}


class RobotPage(ctk.CTkScrollableFrame):
    """Full robot connection + movement + status control page."""

    def __init__(self, master, robot: RobotController, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.robot = robot
        self.grid_columnconfigure((0, 1), weight=1, uniform="robot")

        self._build_connection_panel()
        self._build_movement_panel()
        self._build_sliders_panel()
        self._build_status_panel()

        self.robot.subscribe(self._on_robot_update)
        self._on_robot_update(self.robot.snapshot)

        self.bind_all("<KeyPress>", self._handle_keypress)

    # ---------------------------------------------------------
    # Connection panel
    # ---------------------------------------------------------

    def _build_connection_panel(self) -> None:
        card = InfoCard(self, title="Robot Connection")
        card.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=0, pady=(0, SIZING.space_sm))
        card.body.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(card.body, text="Port", text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).grid(row=0, column=0, sticky="w", pady=4)
        self.port_dropdown = ctk.CTkComboBox(
            card.body, values=["No ports found"], fg_color=PALETTE.bg_input,
            border_color=PALETTE.border, button_color=PALETTE.accent,
            dropdown_fg_color=PALETTE.bg_elevated,
        )
        self.port_dropdown.grid(row=0, column=1, sticky="ew", padx=SIZING.space_sm, pady=4)

        ctk.CTkLabel(card.body, text="Baud", text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).grid(row=0, column=2, sticky="w", pady=4)
        self.baud_dropdown = ctk.CTkComboBox(
            card.body, values=[str(b) for b in SERIAL_DEFAULTS.baud_rates],
            fg_color=PALETTE.bg_input, border_color=PALETTE.border,
            button_color=PALETTE.accent, dropdown_fg_color=PALETTE.bg_elevated, width=110,
        )
        self.baud_dropdown.set(str(SERIAL_DEFAULTS.default_baud_rate))
        self.baud_dropdown.grid(row=0, column=3, sticky="w", padx=SIZING.space_sm, pady=4)

        button_row = ctk.CTkFrame(card.body, fg_color="transparent")
        button_row.grid(row=1, column=0, columnspan=4, sticky="w", pady=(SIZING.space_sm, 0))

        SecondaryButton(button_row, text="⟳ Refresh Ports", command=self._refresh_ports, width=140).pack(side="left", padx=(0, SIZING.space_sm))
        self.connect_btn = PrimaryButton(button_row, text="Connect", command=self._toggle_connection, width=140)
        self.connect_btn.pack(side="left", padx=(0, SIZING.space_sm))
        SecondaryButton(button_row, text="⟲ Reconnect", command=self.robot.reconnect, width=140).pack(side="left")

        self._refresh_ports()

    def _refresh_ports(self) -> None:
        ports = self.robot.available_ports()
        if ports:
            values = [f"{p.device} — {p.description}" for p in ports]
            self.port_dropdown.configure(values=values)
            self.port_dropdown.set(values[0])
        else:
            self.port_dropdown.configure(values=["No ports found"])
            self.port_dropdown.set("No ports found")

    def _toggle_connection(self) -> None:
        if self.robot.snapshot.connection_status == ConnectionStatus.CONNECTED:
            self.robot.disconnect()
            return
        selection = self.port_dropdown.get()
        if not selection or selection == "No ports found":
            ErrorDialog(self, "No Port Selected", "Please select a valid serial port before connecting.")
            return
        port = selection.split(" — ")[0].strip()
        baud = int(self.baud_dropdown.get())
        self.robot.connect(port, baud)

    # ---------------------------------------------------------
    # Movement panel
    # ---------------------------------------------------------

    def _build_movement_panel(self) -> None:
        card = InfoCard(self, title="Movement Controls")
        card.grid(row=1, column=0, sticky="nsew", padx=(0, SIZING.space_sm), pady=SIZING.space_sm)

        jog_frame = ctk.CTkFrame(card.body, fg_color="transparent")
        jog_frame.pack(pady=(0, SIZING.space_md))
        for c in range(3):
            jog_frame.grid_columnconfigure(c, weight=1)

        def jog_btn(parent, text, axis, row, col):
            btn = SecondaryButton(parent, text=text, width=64, height=48,
                                   command=lambda: self.robot.jog(axis))
            btn.grid(row=row, column=col, padx=4, pady=4)
            return btn

        jog_btn(jog_frame, "Y+", Axis.Y_POS, 0, 1)
        jog_btn(jog_frame, "X-", Axis.X_NEG, 1, 0)
        home_btn = PrimaryButton(jog_frame, text="HOME", width=64, height=48, command=self.robot.home)
        home_btn.grid(row=1, column=1, padx=4, pady=4)
        jog_btn(jog_frame, "X+", Axis.X_POS, 1, 2)
        jog_btn(jog_frame, "Y-", Axis.Y_NEG, 2, 1)

        z_frame = ctk.CTkFrame(card.body, fg_color="transparent")
        z_frame.pack(pady=(0, SIZING.space_md))
        jog_btn(z_frame, "Z+", Axis.Z_POS, 0, 0)
        jog_btn(z_frame, "Z-", Axis.Z_NEG, 0, 1)
        jog_btn(z_frame, "R+", Axis.R_POS, 0, 2)
        jog_btn(z_frame, "R-", Axis.R_NEG, 0, 3)

        action_frame = ctk.CTkFrame(card.body, fg_color="transparent")
        action_frame.pack(fill="x", pady=(0, SIZING.space_md))
        SecondaryButton(action_frame, text="Pick", command=self.robot.pick, width=90).pack(side="left", padx=4)
        SecondaryButton(action_frame, text="Place", command=self.robot.place, width=90).pack(side="left", padx=4)
        SecondaryButton(action_frame, text="Reset", command=self.robot.reset, width=90).pack(side="left", padx=4)
        DangerButton(action_frame, text="Stop", command=self.robot.stop, width=90).pack(side="left", padx=4)

        EmergencyStopButton(card.body, command=self._confirm_emergency_stop).pack(fill="x", pady=(SIZING.space_sm, 0))

        hint = ctk.CTkLabel(
            card.body, text="Shortcuts: W/A/S/D/Q/E jog · Z/C rotate · Space stop · Esc E-Stop · H home",
            text_color=PALETTE.text_muted, font=ctk.CTkFont(size=TYPOGRAPHY.size_caption),
        )
        hint.pack(pady=(SIZING.space_sm, 0))

    def _confirm_emergency_stop(self) -> None:
        ConfirmDialog(
            self, title="Confirm Emergency Stop",
            message="This will immediately halt all robot motion. Continue?",
            on_confirm=self.robot.emergency_stop, confirm_text="STOP NOW", danger=True,
        )

    # ---------------------------------------------------------
    # Sliders panel
    # ---------------------------------------------------------

    def _build_sliders_panel(self) -> None:
        card = InfoCard(self, title="Speed / Acceleration / Rotation / Grip")
        card.grid(row=1, column=1, sticky="nsew", padx=(SIZING.space_sm, 0), pady=SIZING.space_sm)

        self.speed_slider, self.speed_value_label = self._build_slider(
            card.body, "Speed", MOTION_LIMITS.speed_min_percent, MOTION_LIMITS.speed_max_percent,
            MOTION_LIMITS.speed_default_percent, self.robot.set_speed, "%",
        )
        self.accel_slider, self.accel_value_label = self._build_slider(
            card.body, "Acceleration", MOTION_LIMITS.acceleration_min_percent,
            MOTION_LIMITS.acceleration_max_percent, MOTION_LIMITS.acceleration_default_percent,
            self.robot.set_acceleration, "%",
        )
        self.rotation_slider, self.rotation_value_label = self._build_slider(
            card.body, "Rotation", MOTION_LIMITS.rotation_min_deg, MOTION_LIMITS.rotation_max_deg,
            MOTION_LIMITS.rotation_default_deg, self.robot.set_rotation, "°",
        )
        self.grip_slider, self.grip_value_label = self._build_slider(
            card.body, "Grip Force", MOTION_LIMITS.grip_force_min_percent,
            MOTION_LIMITS.grip_force_max_percent, MOTION_LIMITS.grip_force_default_percent,
            self.robot.set_grip_force, "%",
        )

    def _build_slider(self, parent, label, minimum, maximum, default, on_change, unit):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_sm)
        row.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(row, fg_color="transparent")
        header.pack(fill="x")
        ctk.CTkLabel(header, text=label, text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(side="left")
        value_label = ctk.CTkLabel(header, text=f"{default:.0f}{unit}", text_color=PALETTE.accent,
                                    font=ctk.CTkFont(size=TYPOGRAPHY.size_small, weight="bold"))
        value_label.pack(side="right")

        def _on_slide(value):
            value_label.configure(text=f"{value:.0f}{unit}")
            on_change(value if isinstance(default, float) else int(value))

        slider = ctk.CTkSlider(
            row, from_=minimum, to=maximum, number_of_steps=int(maximum - minimum),
            progress_color=PALETTE.accent, button_color=PALETTE.accent,
            button_hover_color=PALETTE.accent_hover, fg_color=PALETTE.bg_input,
            command=_on_slide,
        )
        slider.set(default)
        slider.pack(fill="x", pady=(4, 0))
        return slider, value_label

    # ---------------------------------------------------------
    # Status readout
    # ---------------------------------------------------------

    def _build_status_panel(self) -> None:
        card = InfoCard(self, title="Live Robot Status")
        card.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(0, SIZING.space_sm))
        card.body.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self._status_labels: dict[str, ctk.CTkLabel] = {}
        fields = ["X", "Y", "Z", "R", "J1", "J2", "J3", "J4", "Temp", "Voltage"]
        for i, field in enumerate(fields):
            cell = ctk.CTkFrame(card.body, fg_color=PALETTE.bg_input, corner_radius=SIZING.radius_sm)
            cell.grid(row=i // 4, column=i % 4, sticky="nsew", padx=4, pady=4)
            ctk.CTkLabel(cell, text=field, text_color=PALETTE.text_muted,
                         font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(pady=(8, 0))
            value_label = ctk.CTkLabel(cell, text="0.00", text_color=PALETTE.text_primary,
                                        font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono,
                                                          size=TYPOGRAPHY.size_body, weight="bold"))
            value_label.pack(pady=(0, 8))
            self._status_labels[field] = value_label

    # ---------------------------------------------------------
    # Reactive + keyboard
    # ---------------------------------------------------------

    def _on_robot_update(self, snapshot: RobotSnapshot) -> None:
        if not self.winfo_exists():
            return
        self.connect_btn.configure(
            text="Disconnect" if snapshot.connection_status == ConnectionStatus.CONNECTED else "Connect"
        )
        labels = self._status_labels
        labels["X"].configure(text=f"{snapshot.x:.2f}")
        labels["Y"].configure(text=f"{snapshot.y:.2f}")
        labels["Z"].configure(text=f"{snapshot.z:.2f}")
        labels["R"].configure(text=f"{snapshot.r:.2f}")
        labels["J1"].configure(text=f"{snapshot.j1:.2f}")
        labels["J2"].configure(text=f"{snapshot.j2:.2f}")
        labels["J3"].configure(text=f"{snapshot.j3:.2f}")
        labels["J4"].configure(text=f"{snapshot.j4:.2f}")
        labels["Temp"].configure(text=f"{snapshot.temperature_c:.1f}°C")
        labels["Voltage"].configure(text=f"{snapshot.voltage_v:.2f}V")

    def _handle_keypress(self, event) -> None:
        if not self.winfo_ismapped():
            return
        key = event.keysym
        if key == "space":
            self.robot.stop()
        elif key == "Escape":
            self._confirm_emergency_stop()
        elif key in ("h", "H"):
            self.robot.home()
        elif key.lower() in _AXIS_KEYMAP:
            self.robot.jog(_AXIS_KEYMAP[key.lower()])
