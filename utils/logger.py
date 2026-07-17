"""
logger.py
=========
Central logging configuration. Provides:
  - A rotating file handler writing to logs/application.log
  - A console (stdout) handler for development
  - A GUI queue handler so the Logs page can stream live log records
    into a themed CTk console widget without polling the filesystem.
"""

from __future__ import annotations

import logging
import logging.handlers
import queue
from typing import Optional

from utils.constants import LOG_FILE, LOGGING_DEFAULTS

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Shared queue that the GUI Logs page reads from on a Tkinter `.after()` poll.
gui_log_queue: "queue.Queue[logging.LogRecord]" = queue.Queue(maxsize=5000)

_configured = False


class _GuiQueueHandler(logging.Handler):
    """Pushes formatted log records into `gui_log_queue` for the GUI console."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if gui_log_queue.full():
                gui_log_queue.get_nowait()
            gui_log_queue.put_nowait(record)
        except queue.Full:
            pass


def configure_logging(level: int = logging.DEBUG) -> None:
    """Idempotently configure the root logger with file, console, and GUI handlers."""
    global _configured
    if _configured:
        return

    root = logging.getLogger()
    root.setLevel(level)

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(LOG_FILE),
        maxBytes=LOGGING_DEFAULTS.log_rotation_max_bytes,
        backupCount=LOGGING_DEFAULTS.log_rotation_backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    gui_handler = _GuiQueueHandler()
    gui_handler.setFormatter(formatter)
    gui_handler.setLevel(logging.DEBUG)

    root.addHandler(file_handler)
    root.addHandler(console_handler)
    root.addHandler(gui_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger, configuring logging on first use."""
    if not _configured:
        configure_logging()
    return logging.getLogger(name)


def drain_gui_log_queue(max_items: int = 50) -> list[logging.LogRecord]:
    """Pop up to `max_items` pending records for the GUI console to render."""
    records: list[logging.LogRecord] = []
    for _ in range(max_items):
        try:
            records.append(gui_log_queue.get_nowait())
        except queue.Empty:
            break
    return records
