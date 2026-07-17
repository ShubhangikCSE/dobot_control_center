"""
config.py
=========
Loads, validates, and persists application settings to config/config.json.
Used by the Settings page and read at startup by main.py / robot & camera
managers to restore the user's last-used theme, port, baud rate, camera
device, and language.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from utils.constants import (
    CONFIG_FILE,
    DEFAULT_LANGUAGE,
    SERIAL_DEFAULTS,
    CAMERA_DEFAULTS,
    MOTION_LIMITS,
)
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AppConfig:
    """Serializable application settings."""

    theme: str = "dark"
    accent_color: str = "cyan"

    robot_port: str = ""
    robot_baud_rate: int = SERIAL_DEFAULTS.default_baud_rate

    camera_device_index: int = CAMERA_DEFAULTS.default_device_index
    camera_brightness: int = CAMERA_DEFAULTS.brightness_default
    camera_contrast: int = CAMERA_DEFAULTS.contrast_default
    camera_exposure: int = CAMERA_DEFAULTS.exposure_default
    camera_grid_overlay: bool = False

    default_speed_percent: int = MOTION_LIMITS.speed_default_percent
    default_acceleration_percent: int = MOTION_LIMITS.acceleration_default_percent
    default_grip_force_percent: int = MOTION_LIMITS.grip_force_default_percent

    language: str = DEFAULT_LANGUAGE
    max_console_lines: int = 500
    csv_logging_enabled: bool = True

    window_width: int = 1600
    window_height: int = 950

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppConfig":
        valid_keys = {f for f in cls.__dataclass_fields__}
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


class ConfigManager:
    """Thread-safe singleton-style manager for reading/writing AppConfig."""

    def __init__(self, path: Path = CONFIG_FILE) -> None:
        self.path = path
        self._lock = threading.Lock()
        self.config: AppConfig = self._load()

    def _load(self) -> AppConfig:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                logger.info("Configuration loaded from %s", self.path)
                return AppConfig.from_dict(data)
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to load config (%s); using defaults", exc)
        return AppConfig()

    def save(self) -> None:
        with self._lock:
            try:
                with open(self.path, "w", encoding="utf-8") as f:
                    json.dump(self.config.to_dict(), f, indent=4)
                logger.info("Configuration saved to %s", self.path)
            except OSError as exc:
                logger.error("Failed to save config: %s", exc)

    def update(self, **kwargs: Any) -> None:
        """Update one or more config fields in-place, then persist."""
        with self._lock:
            for key, value in kwargs.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
                else:
                    logger.warning("Ignoring unknown config key: %s", key)
        self.save()

    def reset_to_defaults(self) -> None:
        with self._lock:
            self.config = AppConfig()
        self.save()
        logger.info("Configuration reset to defaults")


# Module-level singleton used across the app.
config_manager = ConfigManager()
