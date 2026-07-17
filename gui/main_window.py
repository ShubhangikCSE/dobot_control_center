"""
main_window.py
==============
The root application window. Instantiates every backend manager
(RobotController, CameraManager, CalibrationManager, ConfigManager,
CsvLogger), builds the topbar/sidebar/content-area shell, and routes
sidebar navigation to the correct page instance without ever destroying
and recreating the window itself.
"""

from __future__ import annotations

import customtkinter as ctk

from utils.constants import (
    APP_NAME, APP_MIN_WINDOW_SIZE, APP_DEFAULT_WINDOW_SIZE, PALETTE, SIZING,
    Page, ConnectionStatus, CameraStatus, RobotState,
)
from utils.config import config_manager
from utils.csv_logger import CsvLogger
from utils.logger import get_logger

from robot.robot_controller import RobotController, RobotSnapshot
from camera.camera import CameraManager
from camera.calibration import CalibrationManager

from gui.topbar import TopBar
from gui.sidebar import Sidebar
from gui.dashboard import DashboardPage
from gui.robot_page import RobotPage
from gui.camera_page import CameraPage
from gui.logs_page import LogsPage
from gui.history_page import HistoryPage
from gui.calibration_page import CalibrationPage
from gui.settings_page import SettingsPage
from gui.about_page import AboutPage
from gui.widgets.dialogs import ErrorDialog

logger = get_logger(__name__)


class MainWindow(ctk.CTk):
    """Root window: shell layout + page router + backend manager ownership."""

    def __init__(self) -> None:
        super().__init__()

        self.title(APP_NAME)
        self.geometry(f"{APP_DEFAULT_WINDOW_SIZE[0]}x{APP_DEFAULT_WINDOW_SIZE[1]}")
        self.minsize(*APP_MIN_WINDOW_SIZE)
        self.configure(fg_color=PALETTE.bg_base)

        # --- Backend managers (single instances shared by every page) ---
        self.config_manager = config_manager
        self.csv_logger = CsvLogger()
        self.robot = RobotController()
        self.camera = CameraManager()
        self.calibration = CalibrationManager()

        self.robot.subscribe(self._on_robot_update)
        self.camera.on_status_change(self._on_camera_status)

        self._pages: dict[Page, ctk.CTkBaseClass] = {}
        self._current_page: Page | None = None

        self._build_layout()
        self._show_page(Page.DASHBOARD)

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.report_callback_exception = self._handle_uncaught_exception

    # ---------------------------------------------------------
    # Layout
    # ---------------------------------------------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.topbar = TopBar(self)
        self.topbar.grid(row=0, column=0, columnspan=2, sticky="ew")

        self.sidebar = Sidebar(self, on_navigate=self._show_page)
        self.sidebar.grid(row=1, column=0, sticky="nsw")

        self.content_area = ctk.CTkFrame(self, fg_color=PALETTE.bg_base, corner_radius=0)
        self.content_area.grid(row=1, column=1, sticky="nsew", padx=SIZING.space_md, pady=SIZING.space_md)
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)

        self.statusbar = ctk.CTkFrame(self, fg_color=PALETTE.bg_surface, height=SIZING.statusbar_height, corner_radius=0)
        self.statusbar.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.statusbar.grid_propagate(False)
        self.statusbar_label = ctk.CTkLabel(
            self.statusbar, text="Ready", text_color=PALETTE.text_muted,
            font=ctk.CTkFont(family="Segoe UI", size=11),
        )
        self.statusbar_label.pack(side="left", padx=SIZING.space_md)

    # ---------------------------------------------------------
    # Page routing (lazy-constructed, cached, never destroyed)
    # ---------------------------------------------------------

    def _get_or_create_page(self, page: Page) -> ctk.CTkBaseClass:
        if page in self._pages:
            return self._pages[page]

        if page == Page.DASHBOARD:
            instance = DashboardPage(self.content_area, self.robot, self.camera)
        elif page == Page.ROBOT:
            instance = RobotPage(self.content_area, self.robot)
        elif page == Page.CAMERA:
            instance = CameraPage(self.content_area, self.camera)
        elif page == Page.LOGS:
            instance = LogsPage(self.content_area, self.csv_logger)
        elif page == Page.HISTORY:
            instance = HistoryPage(self.content_area, self.robot)
        elif page == Page.CALIBRATION:
            instance = CalibrationPage(self.content_area, self.camera, self.calibration)
        elif page == Page.SETTINGS:
            instance = SettingsPage(self.content_area, self.config_manager)
        elif page == Page.ABOUT:
            instance = AboutPage(self.content_area)
        else:
            raise ValueError(f"Unknown page: {page}")

        instance.grid(row=0, column=0, sticky="nsew")
        self._pages[page] = instance
        return instance

    def _show_page(self, page: Page) -> None:
        try:
            instance = self._get_or_create_page(page)
        except Exception:
            logger.exception("Failed to build page %s", page.value)
            ErrorDialog(self, "Page Load Error", f"Could not load the {page.value} page.")
            return

        for other_page, other_instance in self._pages.items():
            if other_page != page:
                other_instance.grid_remove()

        instance.grid()
        self.sidebar.set_active(page)
        self._current_page = page
        self.statusbar_label.configure(text=f"Viewing: {page.value.capitalize()}")

    # ---------------------------------------------------------
    # Reactive top-level updates (topbar mirrors backend state)
    # ---------------------------------------------------------

    def _on_robot_update(self, snapshot: RobotSnapshot) -> None:
        if not self.winfo_exists():
            return
        self.after(0, self._apply_robot_update, snapshot)

    def _apply_robot_update(self, snapshot: RobotSnapshot) -> None:
        if not self.winfo_exists():
            return
        self.topbar.update_connection(snapshot.connection_status)
        self.topbar.update_robot_state(snapshot.robot_state)
        self.topbar.set_emergency_active(snapshot.robot_state == RobotState.EMERGENCY_STOPPED)

    def _on_camera_status(self, status: CameraStatus, message: str) -> None:
        if not self.winfo_exists():
            return
        self.after(0, lambda: self.topbar.update_camera(status, message if status != CameraStatus.LIVE else "Live"))

    # ---------------------------------------------------------
    # Error handling / shutdown
    # ---------------------------------------------------------

    def _handle_uncaught_exception(self, exc_type, exc_value, exc_tb) -> None:
        logger.error("Uncaught exception", exc_info=(exc_type, exc_value, exc_tb))
        try:
            ErrorDialog(self, "Unexpected Error", str(exc_value), details=exc_type.__name__)
        except Exception:
            pass

    def _on_close(self) -> None:
        logger.info("Application shutting down")
        try:
            self.robot.disconnect()
        except Exception:
            logger.exception("Error while disconnecting robot on shutdown")
        try:
            self.camera.stop()
        except Exception:
            logger.exception("Error while stopping camera on shutdown")
        self.destroy()
