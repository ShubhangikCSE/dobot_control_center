"""
camera_page.py
==============
Live camera control page: device selection, start/stop stream, snapshot
and video recording, brightness/contrast/exposure sliders, FPS counter,
and grid overlay toggle for calibration reference.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, CAMERA_DEFAULTS, CameraStatus, CAMERA_STATUS_COLOR
from gui.widgets.cards import InfoCard, StatusCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton, ToggleButton
from gui.widgets.dialogs import ToastNotification
from camera.camera import CameraManager, scan_camera_devices
from camera.vision import frame_to_ctk_image, blank_frame


class CameraPage(ctk.CTkScrollableFrame):
    """Live feed viewer plus device and image-quality controls."""

    def __init__(self, master, camera: CameraManager, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.camera = camera
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        self._build_feed_panel()
        self._build_controls_panel()

        self.camera.on_frame(self._on_frame)
        self.camera.on_status_change(self._on_status)
        self._on_status(CameraStatus.OFFLINE, "Camera not started")

    # ---------------------------------------------------------
    # Feed panel
    # ---------------------------------------------------------

    def _build_feed_panel(self) -> None:
        card = InfoCard(self, title="Live Feed")
        card.grid(row=0, column=0, sticky="nsew", padx=(0, SIZING.space_sm))

        self.feed_label = ctk.CTkLabel(card.body, text="", fg_color=PALETTE.bg_base)
        self.feed_label.pack(fill="both", expand=True)
        self._render_frame(blank_frame(CAMERA_DEFAULTS.frame_width, CAMERA_DEFAULTS.frame_height))

        info_row = ctk.CTkFrame(card.body, fg_color="transparent")
        info_row.pack(fill="x", pady=(SIZING.space_sm, 0))
        self.fps_label = ctk.CTkLabel(info_row, text="0.0 FPS", text_color=PALETTE.text_secondary,
                                       font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_small))
        self.fps_label.pack(side="left")

        button_row = ctk.CTkFrame(card.body, fg_color="transparent")
        button_row.pack(fill="x", pady=(SIZING.space_sm, 0))
        PrimaryButton(button_row, text="📸 Snapshot", command=self._take_snapshot, width=130).pack(side="left", padx=(0, SIZING.space_sm))
        self.record_btn = SecondaryButton(button_row, text="⏺ Record", command=self._toggle_recording, width=130)
        self.record_btn.pack(side="left")

    # ---------------------------------------------------------
    # Controls panel
    # ---------------------------------------------------------

    def _build_controls_panel(self) -> None:
        status_card = StatusCard(self, title="Camera Status", status_text="Offline",
                                  status_color=CAMERA_STATUS_COLOR[CameraStatus.OFFLINE])
        status_card.grid(row=0, column=1, sticky="new", padx=(SIZING.space_sm, 0), pady=(0, SIZING.space_sm))
        self.status_card = status_card

        card = InfoCard(self, title="Camera Controls")
        card.grid(row=1, column=1, sticky="nsew", padx=(SIZING.space_sm, 0))

        ctk.CTkLabel(card.body, text="Device", text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(anchor="w")
        self.device_dropdown = ctk.CTkComboBox(
            card.body, values=["0"], fg_color=PALETTE.bg_input, border_color=PALETTE.border,
            button_color=PALETTE.accent, dropdown_fg_color=PALETTE.bg_elevated,
        )
        self.device_dropdown.pack(fill="x", pady=(4, SIZING.space_sm))

        btn_row = ctk.CTkFrame(card.body, fg_color="transparent")
        btn_row.pack(fill="x", pady=(0, SIZING.space_md))
        SecondaryButton(btn_row, text="⟳ Scan", command=self._scan_devices, width=90).pack(side="left", padx=(0, SIZING.space_sm))
        self.start_btn = PrimaryButton(btn_row, text="Start", command=self._toggle_stream, width=90)
        self.start_btn.pack(side="left")

        self.brightness_slider = self._build_slider(
            card.body, "Brightness", CAMERA_DEFAULTS.brightness_min, CAMERA_DEFAULTS.brightness_max,
            CAMERA_DEFAULTS.brightness_default, self.camera.set_brightness,
        )
        self.contrast_slider = self._build_slider(
            card.body, "Contrast", CAMERA_DEFAULTS.contrast_min, CAMERA_DEFAULTS.contrast_max,
            CAMERA_DEFAULTS.contrast_default, self.camera.set_contrast,
        )
        self.exposure_slider = self._build_slider(
            card.body, "Exposure", CAMERA_DEFAULTS.exposure_min, CAMERA_DEFAULTS.exposure_max,
            CAMERA_DEFAULTS.exposure_default, self.camera.set_exposure,
        )

        self.grid_toggle = ToggleButton(
            card.body, text_on="Grid Overlay: ON", text_off="Grid Overlay: OFF",
            on_toggle=self.camera.set_grid_overlay,
        )
        self.grid_toggle.pack(fill="x", pady=(SIZING.space_sm, 0))

        self._scan_devices()

    def _build_slider(self, parent, label, minimum, maximum, default, on_change):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_sm)
        header = ctk.CTkFrame(row, fg_color="transparent")
        header.pack(fill="x")
        ctk.CTkLabel(header, text=label, text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_small)).pack(side="left")
        value_label = ctk.CTkLabel(header, text=str(default), text_color=PALETTE.accent,
                                    font=ctk.CTkFont(size=TYPOGRAPHY.size_small, weight="bold"))
        value_label.pack(side="right")

        def _on_slide(value):
            value_label.configure(text=f"{value:.0f}")
            on_change(int(value))

        slider = ctk.CTkSlider(
            row, from_=minimum, to=maximum, progress_color=PALETTE.accent,
            button_color=PALETTE.accent, button_hover_color=PALETTE.accent_hover,
            fg_color=PALETTE.bg_input, command=_on_slide,
        )
        slider.set(default)
        slider.pack(fill="x", pady=(4, 0))
        return slider

    # ---------------------------------------------------------
    # Actions
    # ---------------------------------------------------------

    def _scan_devices(self) -> None:
        devices = scan_camera_devices()
        values = [str(d) for d in devices] or ["0"]
        self.device_dropdown.configure(values=values)
        self.device_dropdown.set(values[0])

    def _toggle_stream(self) -> None:
        if self.camera.status == CameraStatus.LIVE:
            self.camera.stop()
            self.start_btn.configure(text="Start")
        else:
            device = int(self.device_dropdown.get())
            self.camera.start(device)
            self.start_btn.configure(text="Stop")

    def _toggle_recording(self) -> None:
        if self.camera.is_recording:
            self.camera.stop_recording()
            self.record_btn.configure(text="⏺ Record", fg_color=PALETTE.bg_card)
        else:
            path = self.camera.start_recording()
            if path:
                self.record_btn.configure(text="⏹ Stop Rec", fg_color=PALETTE.error)

    def _take_snapshot(self) -> None:
        path = self.camera.take_snapshot()
        if path:
            ToastNotification(self.winfo_toplevel(), f"Snapshot saved: {path.name}", color=PALETTE.success)
        else:
            ToastNotification(self.winfo_toplevel(), "No frame available to capture", color=PALETTE.error)

    # ---------------------------------------------------------
    # Reactive updates
    # ---------------------------------------------------------

    def _on_frame(self, frame) -> None:
        if not self.winfo_exists():
            return
        self._render_frame(frame)
        self.fps_label.configure(text=f"{self.camera.fps:.1f} FPS")

    def _render_frame(self, frame) -> None:
        try:
            image = frame_to_ctk_image(frame, size=(CAMERA_DEFAULTS.frame_width, CAMERA_DEFAULTS.frame_height))
            self.feed_label.configure(image=image, text="")
        except Exception:
            pass

    def _on_status(self, status: CameraStatus, message: str) -> None:
        if not self.winfo_exists():
            return
        self.status_card.update_status(status.value.capitalize(), CAMERA_STATUS_COLOR[status], subtitle=message)
        if status != CameraStatus.LIVE:
            self.start_btn.configure(text="Start")
