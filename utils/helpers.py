"""
helpers.py
==========
Small, pure, dependency-light utility functions shared by the GUI, robot,
and camera layers. Nothing in this module holds state — everything here
is a pure function so it can be safely called from any thread.
"""

from __future__ import annotations

import math
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from utils.constants import LOGGING_DEFAULTS


# ============================================================
# NUMERIC HELPERS
# ============================================================

def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp value into the inclusive [minimum, maximum] range."""
    return max(minimum, min(maximum, value))


def safe_float(value, default: float = 0.0) -> float:
    """Parse value as float, returning `default` on any failure."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value, default: int = 0) -> int:
    """Parse value as int, returning `default` on any failure."""
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def map_range(value: float, in_min: float, in_max: float,
               out_min: float, out_max: float) -> float:
    """Linearly map value from [in_min, in_max] to [out_min, out_max]."""
    if in_max - in_min == 0:
        return out_min
    ratio = (value - in_min) / (in_max - in_min)
    return out_min + ratio * (out_max - out_min)


def percent_to_range(percent: float, minimum: float, maximum: float) -> float:
    """Convert a 0-100 percent value into an absolute value in [minimum, maximum]."""
    percent = clamp(percent, 0.0, 100.0)
    return minimum + (percent / 100.0) * (maximum - minimum)


def distance_3d(p1: tuple[float, float, float], p2: tuple[float, float, float]) -> float:
    """Euclidean distance between two 3D points."""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(p1, p2)))


# ============================================================
# TIME / TIMESTAMP HELPERS
# ============================================================

def now_timestamp() -> str:
    """Current time formatted per LOGGING_DEFAULTS.timestamp_format."""
    return datetime.now().strftime(LOGGING_DEFAULTS.timestamp_format)


def now_time_only() -> str:
    """Current time as HH:MM:SS, used for the topbar clock."""
    return datetime.now().strftime("%H:%M:%S")


def ms_to_readable(duration_ms: float) -> str:
    """Format a millisecond duration as a short human-readable string."""
    if duration_ms < 1000:
        return f"{duration_ms:.0f} ms"
    seconds = duration_ms / 1000.0
    if seconds < 60:
        return f"{seconds:.2f} s"
    minutes, seconds = divmod(seconds, 60)
    return f"{int(minutes)}m {seconds:.1f}s"


class Stopwatch:
    """Simple context-manager stopwatch returning elapsed milliseconds."""

    def __init__(self) -> None:
        self._start: float = 0.0
        self.elapsed_ms: float = 0.0

    def __enter__(self) -> "Stopwatch":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_exc) -> None:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000.0


# ============================================================
# FORMATTING HELPERS
# ============================================================

def format_coordinate(value: float, decimals: int = 2) -> str:
    """Format a coordinate value with a fixed decimal count and sign."""
    return f"{value:+.{decimals}f}"


def format_port_name(device: str, description: Optional[str] = None) -> str:
    """Build a human-friendly serial port label for dropdowns."""
    if description and description.lower() != "n/a":
        return f"{device} — {description}"
    return device


def human_file_size(num_bytes: int) -> str:
    """Format a byte count as a human-readable file size string."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


# ============================================================
# ID / FILE HELPERS
# ============================================================

def generate_id(prefix: str = "cmd") -> str:
    """Generate a short unique identifier, e.g. for command history rows."""
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def ensure_dir(path: Path) -> Path:
    """Create `path` (and parents) if missing, then return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def unique_export_path(directory: Path, stem: str, extension: str) -> Path:
    """Return a non-colliding file path inside `directory` for exports."""
    candidate = directory / f"{stem}.{extension}"
    counter = 1
    while candidate.exists():
        candidate = directory / f"{stem}_{counter}.{extension}"
        counter += 1
    return candidate
