"""
settings_page.py
=================
Application settings form backed by utils.config.ConfigManager: theme,
default camera device, default robot port/baud, language, log
preferences, and explicit Save/Load/Reset actions.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import PALETTE, SIZING, TYPOGRAPHY, SUPPORTED_LANGUAGES, SERIAL_DEFAULTS
from utils.config import ConfigManager
from gui.widgets.cards import InfoCard
from gui.widgets.buttons import PrimaryButton, SecondaryButton, DangerButton, ToggleButton
from gui.widgets.dialogs import ToastNotification, ConfirmDialog


class SettingsPage(ctk.CTkScrollableFrame):
    """Editable settings form, applied immediately and persisted on Save."""

    def __init__(self, master, config_manager: ConfigManager, **kwargs):
        defaults = dict(fg_color=PALETTE.bg_base, corner_radius=0)
        defaults.update(kwargs)
        super().__init__(master, **defaults)

        self.config_manager = config_manager
        cfg = config_manager.config

        self._build_appearance_section(cfg)
        self._build_robot_section(cfg)
        self._build_camera_section(cfg)
        self._build_logging_section(cfg)
        self._build_actions()

    def _build_appearance_section(self, cfg) -> None:
        card = InfoCard(self, title="Appearance")
        card.pack(fill="x", pady=(0, SIZING.space_sm))

        row = ctk.CTkFrame(card.body, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row, text="Theme", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.theme_dropdown = ctk.CTkComboBox(row, values=["dark", "light", "system"],
                                               fg_color=PALETTE.bg_input, border_color=PALETTE.border,
                                               button_color=PALETTE.accent, dropdown_fg_color=PALETTE.bg_elevated)
        self.theme_dropdown.set(cfg.theme)
        self.theme_dropdown.pack(side="left")

        row2 = ctk.CTkFrame(card.body, fg_color="transparent")
        row2.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row2, text="Language", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.language_dropdown = ctk.CTkComboBox(
            row2, values=list(SUPPORTED_LANGUAGES.values()),
            fg_color=PALETTE.bg_input, border_color=PALETTE.border,
            button_color=PALETTE.accent, dropdown_fg_color=PALETTE.bg_elevated,
        )
        self.language_dropdown.set(SUPPORTED_LANGUAGES.get(cfg.language, "English"))
        self.language_dropdown.pack(side="left")

    def _build_robot_section(self, cfg) -> None:
        card = InfoCard(self, title="Robot Defaults")
        card.pack(fill="x", pady=SIZING.space_sm)

        row = ctk.CTkFrame(card.body, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row, text="Default Port", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.port_entry = ctk.CTkEntry(row, fg_color=PALETTE.bg_input, border_color=PALETTE.border)
        self.port_entry.insert(0, cfg.robot_port)
        self.port_entry.pack(side="left", fill="x", expand=True)

        row2 = ctk.CTkFrame(card.body, fg_color="transparent")
        row2.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row2, text="Default Baud Rate", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.baud_dropdown = ctk.CTkComboBox(row2, values=[str(b) for b in SERIAL_DEFAULTS.baud_rates],
                                              fg_color=PALETTE.bg_input, border_color=PALETTE.border,
                                              button_color=PALETTE.accent, dropdown_fg_color=PALETTE.bg_elevated)
        self.baud_dropdown.set(str(cfg.robot_baud_rate))
        self.baud_dropdown.pack(side="left")

    def _build_camera_section(self, cfg) -> None:
        card = InfoCard(self, title="Camera Defaults")
        card.pack(fill="x", pady=SIZING.space_sm)

        row = ctk.CTkFrame(card.body, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row, text="Default Device Index", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.device_entry = ctk.CTkEntry(row, fg_color=PALETTE.bg_input, border_color=PALETTE.border, width=80)
        self.device_entry.insert(0, str(cfg.camera_device_index))
        self.device_entry.pack(side="left")

        self.grid_toggle = ToggleButton(
            card.body, text_on="Grid Overlay: ON by default", text_off="Grid Overlay: OFF by default",
            initial=cfg.camera_grid_overlay,
        )
        self.grid_toggle.pack(fill="x", pady=(SIZING.space_sm, 0))

    def _build_logging_section(self, cfg) -> None:
        card = InfoCard(self, title="Logging")
        card.pack(fill="x", pady=SIZING.space_sm)

        row = ctk.CTkFrame(card.body, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_xs)
        ctk.CTkLabel(row, text="Max Console Lines", text_color=PALETTE.text_secondary, width=160, anchor="w").pack(side="left")
        self.max_lines_entry = ctk.CTkEntry(row, fg_color=PALETTE.bg_input, border_color=PALETTE.border, width=100)
        self.max_lines_entry.insert(0, str(cfg.max_console_lines))
        self.max_lines_entry.pack(side="left")

        self.csv_toggle = ToggleButton(
            card.body, text_on="CSV Logging: ENABLED", text_off="CSV Logging: DISABLED",
            initial=cfg.csv_logging_enabled,
        )
        self.csv_toggle.pack(fill="x", pady=(SIZING.space_sm, 0))

    def _build_actions(self) -> None:
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", pady=SIZING.space_md)
        PrimaryButton(row, text="Save Configuration", command=self._save, width=180).pack(side="left", padx=(0, SIZING.space_sm))
        SecondaryButton(row, text="Load Configuration", command=self._load, width=180).pack(side="left", padx=(0, SIZING.space_sm))
        DangerButton(row, text="Reset to Defaults", command=self._confirm_reset, width=180).pack(side="left")

    def _save(self) -> None:
        language_code = next(
            (code for code, name in SUPPORTED_LANGUAGES.items() if name == self.language_dropdown.get()),
            "en",
        )
        self.config_manager.update(
            theme=self.theme_dropdown.get(),
            language=language_code,
            robot_port=self.port_entry.get(),
            robot_baud_rate=int(self.baud_dropdown.get()),
            camera_device_index=int(self.device_entry.get() or 0),
            camera_grid_overlay=self.grid_toggle.is_on,
            max_console_lines=int(self.max_lines_entry.get() or 500),
            csv_logging_enabled=self.csv_toggle.is_on,
        )
        ToastNotification(self.winfo_toplevel(), "Configuration saved", color=PALETTE.success)

    def _load(self) -> None:
        self.config_manager.config = self.config_manager._load()
        cfg = self.config_manager.config
        self.theme_dropdown.set(cfg.theme)
        self.port_entry.delete(0, "end")
        self.port_entry.insert(0, cfg.robot_port)
        self.baud_dropdown.set(str(cfg.robot_baud_rate))
        self.device_entry.delete(0, "end")
        self.device_entry.insert(0, str(cfg.camera_device_index))
        ToastNotification(self.winfo_toplevel(), "Configuration reloaded from disk", color=PALETTE.info)

    def _confirm_reset(self) -> None:
        ConfirmDialog(
            self, title="Reset Settings", message="This restores all settings to factory defaults. Continue?",
            on_confirm=self._do_reset, confirm_text="Reset", danger=True,
        )

    def _do_reset(self) -> None:
        self.config_manager.reset_to_defaults()
        ToastNotification(self.winfo_toplevel(), "Settings reset — reopen this page to see defaults", color=PALETTE.warning)
