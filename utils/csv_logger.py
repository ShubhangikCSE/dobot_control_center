"""
csv_logger.py
=============
Appends every executed robot command to a CSV file for durable history,
and provides read-back/search/export utilities for the History and Logs
pages. Thread-safe: all writes go through a lock since commands can be
logged from the serial worker thread while the GUI reads concurrently.
"""

from __future__ import annotations

import csv
import shutil
import threading
from pathlib import Path
from typing import Optional

from utils.constants import CSV_LOG_FILE, EXPORTS_DIR, LOGGING_DEFAULTS
from utils.helpers import now_timestamp, unique_export_path
from utils.logger import get_logger

logger = get_logger(__name__)


class CsvLogger:
    """Append-only CSV log of executed commands, with search and export."""

    def __init__(self, path: Path = CSV_LOG_FILE) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._ensure_header()

    def _ensure_header(self) -> None:
        with self._lock:
            if not self.path.exists() or self.path.stat().st_size == 0:
                with open(self.path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(LOGGING_DEFAULTS.csv_header)

    def log_command(
        self,
        command: str,
        parameters: str,
        status: str,
        duration_ms: float,
        message: str = "",
        timestamp: Optional[str] = None,
    ) -> None:
        """Append a single command execution record."""
        row = [
            timestamp or now_timestamp(),
            command,
            parameters,
            status,
            f"{duration_ms:.1f}",
            message,
        ]
        try:
            with self._lock:
                with open(self.path, "a", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(row)
        except OSError as exc:
            logger.error("Failed to write CSV log row: %s", exc)

    def read_all(self, limit: Optional[int] = None) -> list[dict[str, str]]:
        """Return all logged rows (most recent last), optionally capped to `limit`."""
        rows: list[dict[str, str]] = []
        try:
            with self._lock:
                with open(self.path, "r", newline="", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    rows = list(reader)
        except OSError as exc:
            logger.error("Failed to read CSV log: %s", exc)
            return []

        if limit is not None and len(rows) > limit:
            rows = rows[-limit:]
        return rows

    def search(self, keyword: str) -> list[dict[str, str]]:
        """Case-insensitive search across all fields of every logged row."""
        keyword = keyword.strip().lower()
        if not keyword:
            return self.read_all()
        return [
            row for row in self.read_all()
            if any(keyword in str(value).lower() for value in row.values())
        ]

    def export(self, destination_dir: Path = EXPORTS_DIR) -> Path:
        """Copy the current CSV log to a timestamped file in the exports folder."""
        target = unique_export_path(destination_dir, "command_history_export", "csv")
        with self._lock:
            shutil.copyfile(self.path, target)
        logger.info("Exported command history to %s", target)
        return target

    def clear(self) -> None:
        """Wipe the log back down to just the header row."""
        with self._lock:
            with open(self.path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(LOGGING_DEFAULTS.csv_header)
        logger.info("Command history log cleared")
