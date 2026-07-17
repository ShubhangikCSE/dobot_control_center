"""
buttons.py
==========
Themed button components layered on top of CTkButton so every button in
the app shares consistent radius, hover animation, and color language
instead of default Tkinter styling.
"""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from utils.animations import animate_color_transition
from utils.constants import PALETTE, SIZING, TYPOGRAPHY, ANIMATION


class PrimaryButton(ctk.CTkButton):
    """Standard accent-colored action button with a smooth hover transition."""

    def __init__(self, master, text: str, command: Optional[Callable] = None, **kwargs):
        defaults = dict(
            fg_color=PALETTE.accent,
            hover_color=PALETTE.accent_hover,
            text_color=PALETTE.text_on_accent,
            corner_radius=SIZING.radius_md,
            height=SIZING.button_height,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body,
                              weight=TYPOGRAPHY.weight_bold),
            border_width=0,
        )
        defaults.update(kwargs)
        super().__init__(master, text=text, command=command, **defaults)


class SecondaryButton(ctk.CTkButton):
    """Outlined / muted button for lower-emphasis actions."""

    def __init__(self, master, text: str, command: Optional[Callable] = None, **kwargs):
        defaults = dict(
            fg_color=PALETTE.bg_card,
            hover_color=PALETTE.bg_card_hover,
            text_color=PALETTE.text_primary,
            corner_radius=SIZING.radius_md,
            height=SIZING.button_height,
            border_width=1,
            border_color=PALETTE.border_light,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body),
        )
        defaults.update(kwargs)
        super().__init__(master, text=text, command=command, **defaults)


class IconButton(ctk.CTkButton):
    """Compact square button for icon-only actions (sidebar collapse, refresh, etc.)."""

    def __init__(self, master, text: str = "", image=None, command: Optional[Callable] = None, **kwargs):
        defaults = dict(
            fg_color="transparent",
            hover_color=PALETTE.bg_card_hover,
            text_color=PALETTE.text_secondary,
            corner_radius=SIZING.radius_sm,
            width=SIZING.button_height_sm,
            height=SIZING.button_height_sm,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body),
        )
        defaults.update(kwargs)
        super().__init__(master, text=text, image=image, command=command, **defaults)


class ToggleButton(ctk.CTkButton):
    """Two-state button (e.g. grid overlay on/off) that swaps color on toggle."""

    def __init__(self, master, text_on: str, text_off: str,
                 on_toggle: Optional[Callable[[bool], None]] = None,
                 initial: bool = False, **kwargs):
        self._is_on = initial
        self._text_on = text_on
        self._text_off = text_off
        self._on_toggle = on_toggle

        defaults = dict(
            corner_radius=SIZING.radius_md,
            height=SIZING.button_height,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body,
                              weight=TYPOGRAPHY.weight_bold),
            border_width=0,
        )
        defaults.update(kwargs)
        super().__init__(master, text=self._label(), command=self._toggle, **defaults)
        self._apply_style()

    def _label(self) -> str:
        return self._text_on if self._is_on else self._text_off

    def _apply_style(self) -> None:
        if self._is_on:
            self.configure(fg_color=PALETTE.accent, hover_color=PALETTE.accent_hover,
                            text_color=PALETTE.text_on_accent)
        else:
            self.configure(fg_color=PALETTE.bg_card, hover_color=PALETTE.bg_card_hover,
                            text_color=PALETTE.text_secondary)

    def _toggle(self) -> None:
        self._is_on = not self._is_on
        self.configure(text=self._label())
        self._apply_style()
        if self._on_toggle:
            self._on_toggle(self._is_on)

    @property
    def is_on(self) -> bool:
        return self._is_on

    def set_state(self, is_on: bool) -> None:
        self._is_on = is_on
        self.configure(text=self._label())
        self._apply_style()


class DangerButton(ctk.CTkButton):
    """High-emphasis red button used for STOP actions."""

    def __init__(self, master, text: str, command: Optional[Callable] = None, **kwargs):
        defaults = dict(
            fg_color=PALETTE.error,
            hover_color="#F1604F",
            text_color="#FFFFFF",
            corner_radius=SIZING.radius_md,
            height=SIZING.button_height,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body,
                              weight=TYPOGRAPHY.weight_bold),
            border_width=0,
        )
        defaults.update(kwargs)
        super().__init__(master, text=text, command=command, **defaults)


class EmergencyStopButton(ctk.CTkButton):
    """
    The big red E-STOP button. Pulses subtly on hover and uses the dedicated
    `emergency` palette color so it's visually unmistakable from any other
    control in the app.
    """

    def __init__(self, master, command: Optional[Callable] = None, **kwargs):
        defaults = dict(
            text="⛔  EMERGENCY STOP",
            fg_color=PALETTE.emergency,
            hover_color=PALETTE.emergency_glow,
            text_color="#FFFFFF",
            corner_radius=SIZING.radius_lg,
            height=SIZING.button_height + 16,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_h3,
                              weight=TYPOGRAPHY.weight_bold),
            border_width=2,
            border_color="#FFFFFF",
        )
        defaults.update(kwargs)
        super().__init__(master, command=command, **defaults)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, _event=None) -> None:
        animate_color_transition(
            self, PALETTE.emergency, PALETTE.emergency_glow,
            duration_ms=ANIMATION.fast, setter="fg_color",
        )

    def _on_leave(self, _event=None) -> None:
        animate_color_transition(
            self, PALETTE.emergency_glow, PALETTE.emergency,
            duration_ms=ANIMATION.fast, setter="fg_color",
        )
