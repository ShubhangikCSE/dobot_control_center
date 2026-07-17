"""
dialogs.py
==========
Themed modal dialogs used across the app instead of stock Tkinter
messageboxes — a confirmation dialog (used before destructive actions
like clearing history or emergency-stop acknowledgement) and an error
dialog (used by the global exception handler and connection failures).
"""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY
from gui.widgets.buttons import PrimaryButton, SecondaryButton, DangerButton


class BaseDialog(ctk.CTkToplevel):
    """Modal dialog shell: centers itself over its parent and grabs focus."""

    def __init__(self, master, title: str, width: int = 420, height: int = 220):
        super().__init__(master)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.configure(fg_color=PALETTE.bg_surface)
        self.transient(master)
        self.grab_set()
        self._center_over(master, width, height)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def _center_over(self, master, width: int, height: int) -> None:
        try:
            master.update_idletasks()
            mx = master.winfo_rootx()
            my = master.winfo_rooty()
            mw = master.winfo_width()
            mh = master.winfo_height()
            x = mx + (mw - width) // 2
            y = my + (mh - height) // 2
            self.geometry(f"{width}x{height}+{max(0, x)}+{max(0, y)}")
        except Exception:
            pass


class ConfirmDialog(BaseDialog):
    """Yes/No confirmation dialog. `on_confirm` fires only if the user accepts."""

    def __init__(self, master, title: str, message: str,
                 on_confirm: Optional[Callable[[], None]] = None,
                 confirm_text: str = "Confirm", cancel_text: str = "Cancel",
                 danger: bool = False):
        super().__init__(master, title=title, width=420, height=210)
        self._on_confirm = on_confirm

        icon = "⚠️" if danger else "❓"
        icon_label = ctk.CTkLabel(self, text=icon, font=ctk.CTkFont(size=32))
        icon_label.grid(row=0, column=0, pady=(SIZING.space_lg, SIZING.space_sm))

        message_label = ctk.CTkLabel(
            self, text=message, wraplength=360, justify="center",
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body),
            text_color=PALETTE.text_primary,
        )
        message_label.grid(row=1, column=0, padx=SIZING.space_lg, sticky="ew")

        button_row = ctk.CTkFrame(self, fg_color="transparent")
        button_row.grid(row=2, column=0, pady=SIZING.space_lg)

        cancel_btn = SecondaryButton(button_row, text=cancel_text, command=self._cancel, width=140)
        cancel_btn.pack(side="left", padx=(0, SIZING.space_sm))

        confirm_cls = DangerButton if danger else PrimaryButton
        confirm_btn = confirm_cls(button_row, text=confirm_text, command=self._confirm, width=140)
        confirm_btn.pack(side="left")

    def _confirm(self) -> None:
        if self._on_confirm:
            self._on_confirm()
        self.destroy()

    def _cancel(self) -> None:
        self.destroy()


class ErrorDialog(BaseDialog):
    """Error/alert dialog with a single acknowledge button."""

    def __init__(self, master, title: str, message: str, details: str = ""):
        height = 240 if details else 200
        super().__init__(master, title=title, width=460, height=height)

        icon_label = ctk.CTkLabel(self, text="⛔", font=ctk.CTkFont(size=32))
        icon_label.grid(row=0, column=0, pady=(SIZING.space_lg, SIZING.space_sm))

        message_label = ctk.CTkLabel(
            self, text=message, wraplength=400, justify="center",
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_body,
                              weight=TYPOGRAPHY.weight_bold),
            text_color=PALETTE.error,
        )
        message_label.grid(row=1, column=0, padx=SIZING.space_lg, sticky="ew")

        if details:
            details_label = ctk.CTkLabel(
                self, text=details, wraplength=400, justify="center",
                font=ctk.CTkFont(family=TYPOGRAPHY.font_family_mono, size=TYPOGRAPHY.size_small),
                text_color=PALETTE.text_secondary,
            )
            details_label.grid(row=2, column=0, padx=SIZING.space_lg, pady=(SIZING.space_xs, 0), sticky="ew")

        ok_btn = PrimaryButton(self, text="OK", command=self.destroy, width=140)
        ok_btn.grid(row=3, column=0, pady=SIZING.space_lg)


class ToastNotification(ctk.CTkToplevel):
    """Small auto-dismissing notification in the corner of the window (non-modal)."""

    def __init__(self, master, message: str, color: str = PALETTE.success, duration_ms: int = 3500):
        super().__init__(master)
        self.overrideredirect(True)
        self.configure(fg_color=PALETTE.bg_elevated)
        self.attributes("-topmost", True)

        frame = ctk.CTkFrame(self, fg_color=PALETTE.bg_elevated, corner_radius=SIZING.radius_md,
                              border_width=1, border_color=color)
        frame.pack(fill="both", expand=True)

        label = ctk.CTkLabel(
            frame, text=message, text_color=PALETTE.text_primary,
            font=ctk.CTkFont(family=TYPOGRAPHY.font_family, size=TYPOGRAPHY.size_small),
            padx=SIZING.space_md, pady=SIZING.space_sm,
        )
        label.pack()

        self._position(master)
        self.after(duration_ms, self._dismiss)

    def _position(self, master) -> None:
        try:
            master.update_idletasks()
            x = master.winfo_rootx() + master.winfo_width() - 320
            y = master.winfo_rooty() + master.winfo_height() - 100
            self.geometry(f"300x50+{max(0, x)}+{max(0, y)}")
        except Exception:
            pass

    def _dismiss(self) -> None:
        try:
            self.destroy()
        except Exception:
            pass
