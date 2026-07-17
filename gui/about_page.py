"""
about_page.py
=============
Static informational page: app name/version, description, tech stack
list, and license text.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import APP_NAME, APP_VERSION, APP_ORGANIZATION, PALETTE, SIZING, TYPOGRAPHY
from gui.widgets.cards import InfoCard

_TECH_STACK = [
    "Python 3.12+", "CustomTkinter", "OpenCV", "PySerial",
    "Pillow", "NumPy", "Threading & Queue", "Dataclasses",
]

_LICENSE_TEXT = (
    "MIT License — this software is provided \"as is\", without warranty of "
    "any kind. See the LICENSE file in the project root for full terms."
)


class AboutPage(ctk.CTkScrollableFrame):
    """Static about/info page."""

    def __init__(self, master, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, SIZING.space_md))

        ctk.CTkLabel(header, text="◆", text_color=PALETTE.accent,
                     font=ctk.CTkFont(size=40)).pack()
        ctk.CTkLabel(header, text=APP_NAME,
                     font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_display,
                                       weight=TYPOGRAPHY.weight_bold),
                     text_color=PALETTE.text_primary).pack(pady=(SIZING.space_sm, 0))
        ctk.CTkLabel(header, text=f"Version {APP_VERSION} · {APP_ORGANIZATION}",
                     text_color=PALETTE.text_secondary,
                     font=ctk.CTkFont(size=TYPOGRAPHY.size_body)).pack()

        desc_card = InfoCard(self, title="About This Application")
        desc_card.pack(fill="x", pady=SIZING.space_sm)
        ctk.CTkLabel(
            desc_card.body, justify="left", anchor="w", wraplength=760,
            text=(
                "Dobot Arm Control Center is an industrial-grade desktop control "
                "suite for Dobot-class robotic arms. It provides live camera "
                "vision, precision jog and Cartesian movement, speed/acceleration/"
                "rotation/grip tuning, full command history with undo/redo, "
                "durable CSV logging, and camera-to-robot coordinate calibration — "
                "all wrapped in a modern, responsive industrial dashboard."
            ),
            text_color=PALETTE.text_secondary, font=ctk.CTkFont(size=TYPOGRAPHY.size_body),
        ).pack(anchor="w")

        tech_card = InfoCard(self, title="Technology Stack")
        tech_card.pack(fill="x", pady=SIZING.space_sm)
        tech_grid = ctk.CTkFrame(tech_card.body, fg_color="transparent")
        tech_grid.pack(fill="x")
        for i, tech in enumerate(_TECH_STACK):
            chip = ctk.CTkLabel(
                tech_grid, text=tech, fg_color=PALETTE.bg_elevated, corner_radius=SIZING.radius_pill,
                text_color=PALETTE.text_primary, font=ctk.CTkFont(size=TYPOGRAPHY.size_small),
                padx=SIZING.space_sm, pady=4,
            )
            chip.grid(row=i // 3, column=i % 3, padx=4, pady=4, sticky="w")

        future_card = InfoCard(self, title="Future Scope")
        future_card.pack(fill="x", pady=SIZING.space_sm)
        ctk.CTkLabel(
            future_card.body, justify="left", anchor="w", wraplength=760,
            text=(
                "Planned enhancements include multi-arm fleet management, "
                "trajectory recording and playback, computer-vision-based pick "
                "targeting, cloud telemetry export, and a plugin API for custom "
                "end-effector tooling."
            ),
            text_color=PALETTE.text_secondary, font=ctk.CTkFont(size=TYPOGRAPHY.size_body),
        ).pack(anchor="w")

        license_card = InfoCard(self, title="License")
        license_card.pack(fill="x", pady=(SIZING.space_sm, SIZING.space_lg))
        ctk.CTkLabel(
            license_card.body, justify="left", anchor="w", wraplength=760,
            text=_LICENSE_TEXT, text_color=PALETTE.text_muted,
            font=ctk.CTkFont(size=TYPOGRAPHY.size_small),
        ).pack(anchor="w")
