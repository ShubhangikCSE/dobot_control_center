"""
main.py
=======
Application entry point. Configures CustomTkinter's appearance mode and
color theme, initializes logging, installs a global exception hook so
uncaught errors are logged and shown to the user instead of crashing
silently, then launches MainWindow's mainloop.
"""

from __future__ import annotations

import sys
import traceback

import customtkinter as ctk

from utils.logger import configure_logging, get_logger
from utils.constants import PALETTE

logger = get_logger(__name__)


def _install_global_exception_hook() -> None:
    """Ensure any exception outside the Tk callback chain is logged, not silent."""

    def _hook(exc_type, exc_value, exc_tb):
        logger.critical(
            "Unhandled exception: %s",
            "".join(traceback.format_exception(exc_type, exc_value, exc_tb)),
        )
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = _hook


def main() -> None:
    configure_logging()
    _install_global_exception_hook()

    logger.info("Starting Dobot Arm Control Center")

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")  # Base theme; overridden by our custom PALETTE per-widget

    # Import after logging/appearance setup so any import-time errors are captured.
    from gui.main_window import MainWindow

    app = MainWindow()
    try:
        app.mainloop()
    except Exception:
        logger.exception("Fatal error in main loop")
        raise
    finally:
        logger.info("Application closed")


if __name__ == "__main__":
    main()
