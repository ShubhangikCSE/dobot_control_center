"""
sidebar.py
==========
Left-hand navigation rail. Renders one button per `Page`, highlights the
active page, and calls back into MainWindow to swap the visible page
without ever recreating the window.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, Page, PAGE_LABELS

# Simple text glyphs stand in for icon assets so the sidebar is fully
# functional without requiring bundled PNGs.
_PAGE_GLYPHS: dict[Page, str] = {
    Page.DASHBOARD: "▦",
    Page.ROBOT: "🦾",
    Page.CAMERA: "📷",
    Page.LOGS: "📜",
    Page.HISTORY: "🕓",
    Page.CALIBRATION: "🎯",
    Page.SETTINGS: "⚙",
    Page.ABOUT: "ℹ",
}


class Sidebar(ctk.CTkFrame):
    """Fixed-width navigation rail with collapse support."""

    def __init__(self, master, on_navigate: Callable[[Page], None], **kwargs):
        defaults = dict(
            fg_color=PALETTE.bg_surface,
            width=SIZING.sidebar_width,
            corner_radius=0,
        )
        defaults.update(kwargs)
        super().__init__(master, **defaults)
        self.grid_propagate(False)

        self._on_navigate = on_navigate
        self._buttons: dict[Page, ctk.CTkButton] = {}
        self._active_page: Page = Page.DASHBOARD
        self._collapsed = False

        self.grid_rowconfigure(len(Page) + 2, weight=1)

        for index, page in enumerate(Page):
            btn = self._build_nav_button(page)
            btn.grid(row=index, column=0, sticky="ew", padx=SIZING.space_sm,
                     pady=(SIZING.space_sm if index == 0 else 2, 2))
            self._buttons[page] = btn

        self.set_active(Page.DASHBOARD)

        collapse_btn = ctk.CTkButton(
            self, text="«  Collapse", fg_color="transparent",
            hover_color=PALETTE.bg_card_hover, text_color=PALETTE.text_muted,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small),
            command=self.toggle_collapse, anchor="w",
        )
        collapse_btn.grid(row=len(Page) + 1, column=0, sticky="ews", padx=SIZING.space_sm, pady=SIZING.space_md)
        self._collapse_btn = collapse_btn

    def _build_nav_button(self, page: Page) -> ctk.CTkButton:
        label = f"{_PAGE_GLYPHS[page]}   {PAGE_LABELS[page]}"
        return ctk.CTkButton(
            self, text=label, anchor="w",
            fg_color="transparent", hover_color=PALETTE.bg_card_hover,
            text_color=PALETTE.text_secondary,
            corner_radius=SIZING.radius_md,
            height=SIZING.button_height,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body),
            command=lambda p=page: self._handle_click(p),
        )

    def _handle_click(self, page: Page) -> None:
        self.set_active(page)
        self._on_navigate(page)

    def set_active(self, page: Page) -> None:
        self._active_page = page
        for p, btn in self._buttons.items():
            if p == page:
                btn.configure(fg_color=PALETTE.accent_soft, text_color=PALETTE.accent)
            else:
                btn.configure(fg_color="transparent", text_color=PALETTE.text_secondary)

    def toggle_collapse(self) -> None:
        self._collapsed = not self._collapsed
        if self._collapsed:
            self.configure(width=SIZING.sidebar_width_collapsed)
            for page, btn in self._buttons.items():
                btn.configure(text=_PAGE_GLYPHS[page])
            self._collapse_btn.configure(text="»")
        else:
            self.configure(width=SIZING.sidebar_width)
            for page, btn in self._buttons.items():
                btn.configure(text=f"{_PAGE_GLYPHS[page]}   {PAGE_LABELS[page]}")
            self._collapse_btn.configure(text="«  Collapse")
