"""
status.py
=========
Small live-status widgets used in the topbar, dashboard, and page headers:
a pulsing "live" dot, a connection badge with label, and a generic
colored status pill.
"""

from __future__ import annotations

from typing import Optional

import customtkinter as ctk

from utils.animations import pulse_widget
from utils.constants import PALETTE, SIZING, TYPOGRAPHY


class LiveIndicator(ctk.CTkLabel):
    """A dot that pulses between two colors while `active=True`."""

    def __init__(self, master, active: bool = False,
                 active_color: str = PALETTE.live_dot,
                 idle_color: str = PALETTE.live_dot_idle, **kwargs):
        defaults = dict(text="●", font=ctk.CTkFont(size=TYPOGRAPHY.size_h3))
        defaults.update(kwargs)
        super().__init__(master, text_color=idle_color, **defaults)

        self._active_color = active_color
        self._idle_color = idle_color
        self._stop_pulse: Optional[callable] = None
        self.set_active(active)

    def set_active(self, active: bool) -> None:
        if self._stop_pulse:
            self._stop_pulse()
            self._stop_pulse = None

        if active:
            self._stop_pulse = pulse_widget(
                self, self._active_color, PALETTE.live_dot_pulse,
                setter="text_color",
            )
        else:
            self.configure(text_color=self._idle_color)


class StatusPill(ctk.CTkFrame):
    """A rounded pill combining a colored dot and a text label."""

    def __init__(self, master, text: str, color: str, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_elevated, corner_radius=SIZING.radius_pill)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.dot = ctk.CTkLabel(self, text="●", text_color=color,
                                 font=ctk.CTkFont(size=TYPOGRAPHY.size_small))
        self.dot.pack(side="left", padx=(SIZING.space_sm, 2), pady=4)

        self.label = ctk.CTkLabel(
            self, text=text,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary,
        )
        self.label.pack(side="left", padx=(0, SIZING.space_sm), pady=4)

    def update(self, text: str, color: str) -> None:
        self.label.configure(text=text)
        self.dot.configure(text_color=color)


class ConnectionBadge(ctk.CTkFrame):
    """Topbar badge showing connection status with an icon-style label + text."""

    def __init__(self, master, label: str, status_text: str, color: str, **kwargs):
        defaults = dict(fg_color="transparent")
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self._label_text = label

        self.name_label = ctk.CTkLabel(
            self, text=f"{label}:",
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small),
            text_color=PALETTE.text_muted,
        )
        self.name_label.pack(side="left", padx=(0, 4))

        self.dot = ctk.CTkLabel(self, text="●", text_color=color,
                                 font=ctk.CTkFont(size=TYPOGRAPHY.size_small))
        self.dot.pack(side="left", padx=(0, 4))

        self.status_label = ctk.CTkLabel(
            self, text=status_text,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary,
        )
        self.status_label.pack(side="left")

    def update(self, status_text: str, color: str) -> None:
        self.status_label.configure(text=status_text)
        self.dot.configure(text_color=color)


class ProgressGauge(ctk.CTkFrame):
    """A labeled horizontal progress bar used for speed/rotation/health gauges."""

    def __init__(self, master, title: str, value_percent: float = 0.0,
                 bar_color: str = PALETTE.accent, **kwargs):
        defaults = dict(fg_color="transparent")
        defaults.update(kwargs)
        super().__init__(master, **defaults)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            header, text=title,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small),
            text_color=PALETTE.text_secondary, anchor="w",
        )
        self.title_label.grid(row=0, column=0, sticky="w")

        self.value_label = ctk.CTkLabel(
            header, text=f"{value_percent:.0f}%",
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary, anchor="e",
        )
        self.value_label.grid(row=0, column=1, sticky="e")

        self.bar = ctk.CTkProgressBar(
            self, progress_color=bar_color, fg_color=PALETTE.bg_input,
            corner_radius=SIZING.radius_pill, height=8,
        )
        self.bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.bar.set(value_percent / 100.0)

    def update_value(self, value_percent: float) -> None:
        value_percent = max(0.0, min(100.0, value_percent))
        self.value_label.configure(text=f"{value_percent:.0f}%")
        self.bar.set(value_percent / 100.0)
