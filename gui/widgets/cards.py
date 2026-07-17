"""
cards.py
========
Reusable rounded "card" panels used throughout the Dashboard and other
pages: a stat card (big value + label + optional trend), a status card
(icon + colored status pill), and a generic info/container card.
"""

from __future__ import annotations

from typing import Optional

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY


class BaseCard(ctk.CTkFrame):
    """Rounded card shell with consistent padding, used as a base for others."""

    def __init__(self, master, **kwargs):
        defaults = dict(
            fg_color=PALETTE.bg_card,
            corner_radius=SIZING.radius_lg,
            border_width=1,
            border_color=PALETTE.border,
        )
        defaults.update(kwargs)
        super().__init__(master, **defaults)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _event=None) -> None:
        try:
            self.configure(fg_color=PALETTE.bg_card_hover)
        except Exception:
            pass

    def _on_leave(self, _event=None) -> None:
        try:
            self.configure(fg_color=PALETTE.bg_card)
        except Exception:
            pass


class StatCard(BaseCard):
    """A large-number metric card, e.g. 'Speed: 65%' or 'Temp: 34.2°C'."""

    def __init__(self, master, title: str, value: str, unit: str = "",
                 icon_text: str = "", value_color: str = PALETTE.text_primary, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=SIZING.space_md, pady=(SIZING.space_md, 0))
        header.grid_columnconfigure(1, weight=1)

        if icon_text:
            icon_label = ctk.CTkLabel(
                header, text=icon_text,
                font=ctk.CTkFont(size=TYPOGRAPHY.size_h2),
                text_color=PALETTE.accent, width=28,
            )
            icon_label.grid(row=0, column=0, sticky="w")

        title_label = ctk.CTkLabel(
            header, text=title.upper(),
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_caption,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_muted, anchor="w",
        )
        title_label.grid(row=0, column=1, sticky="w", padx=(SIZING.space_sm, 0))

        value_row = ctk.CTkFrame(self, fg_color="transparent")
        value_row.grid(row=1, column=0, sticky="w", padx=SIZING.space_md,
                        pady=(SIZING.space_xs, SIZING.space_md))

        self.value_label = ctk.CTkLabel(
            value_row, text=value,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_display,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=value_color,
        )
        self.value_label.pack(side="left")

        if unit:
            unit_label = ctk.CTkLabel(
                value_row, text=f" {unit}",
                font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body),
                text_color=PALETTE.text_secondary,
            )
            unit_label.pack(side="left", anchor="s", pady=(0, 6))

    def update_value(self, value: str, value_color: Optional[str] = None) -> None:
        self.value_label.configure(text=value)
        if value_color:
            self.value_label.configure(text_color=value_color)


class StatusCard(BaseCard):
    """Card showing a title plus a colored status pill (Connected / Live / etc.)."""

    def __init__(self, master, title: str, status_text: str, status_color: str,
                 subtitle: str = "", **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            self, text=title.upper(),
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_caption,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_muted, anchor="w",
        )
        title_label.grid(row=0, column=0, sticky="ew", padx=SIZING.space_md, pady=(SIZING.space_md, SIZING.space_xs))

        pill_row = ctk.CTkFrame(self, fg_color="transparent")
        pill_row.grid(row=1, column=0, sticky="w", padx=SIZING.space_md, pady=(0, SIZING.space_xs))

        self.dot = ctk.CTkLabel(pill_row, text="●", text_color=status_color,
                                 font=ctk.CTkFont(size=TYPOGRAPHY.size_h3))
        self.dot.pack(side="left")

        self.status_label = ctk.CTkLabel(
            pill_row, text=status_text,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_h3,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary,
        )
        self.status_label.pack(side="left", padx=(SIZING.space_xs, 0))

        if subtitle:
            self.subtitle_label = ctk.CTkLabel(
                self, text=subtitle,
                font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small),
                text_color=PALETTE.text_secondary, anchor="w",
            )
            self.subtitle_label.grid(row=2, column=0, sticky="ew", padx=SIZING.space_md,
                                      pady=(0, SIZING.space_md))
        else:
            self.subtitle_label = None

    def update_status(self, status_text: str, status_color: str, subtitle: Optional[str] = None) -> None:
        self.dot.configure(text_color=status_color)
        self.status_label.configure(text=status_text)
        if subtitle is not None and self.subtitle_label is not None:
            self.subtitle_label.configure(text=subtitle)


class InfoCard(BaseCard):
    """Generic titled container card for arbitrary content (used as a section shell)."""

    def __init__(self, master, title: str, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            self, text=title,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_h3,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.text_primary, anchor="w",
        )
        title_label.grid(row=0, column=0, sticky="ew", padx=SIZING.space_md, pady=(SIZING.space_md, SIZING.space_sm))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=SIZING.space_md, pady=(0, SIZING.space_md))
        self.grid_rowconfigure(1, weight=1)
