"""
constants.py
============
Central, single-source-of-truth definitions for the Dobot Arm Control Center.

Every visual token (color, font, spacing), filesystem path, hardware default,
and shared enum used across the application is defined here. No other module
should hardcode a color hex value, font name, or magic number that belongs
in this file — import it from here instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Final


# ============================================================
# APPLICATION METADATA
# ============================================================

APP_NAME: Final[str] = "Dobot Arm Control Center"
APP_VERSION: Final[str] = "1.0.0"
APP_ORGANIZATION: Final[str] = "Industrial Automation Suite"
APP_MIN_WINDOW_SIZE: Final[tuple[int, int]] = (1280, 800)
APP_DEFAULT_WINDOW_SIZE: Final[tuple[int, int]] = (1600, 950)


# ============================================================
# FILESYSTEM PATHS
# ============================================================

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent

ASSETS_DIR: Final[Path] = PROJECT_ROOT / "assets"
ICONS_DIR: Final[Path] = ASSETS_DIR / "icons"
IMAGES_DIR: Final[Path] = ASSETS_DIR / "images"
THEMES_DIR: Final[Path] = ASSETS_DIR / "themes"

CONFIG_DIR: Final[Path] = PROJECT_ROOT / "config"
CONFIG_FILE: Final[Path] = CONFIG_DIR / "config.json"

LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
LOG_FILE: Final[Path] = LOGS_DIR / "application.log"
CSV_LOG_FILE: Final[Path] = LOGS_DIR / "command_log.csv"

EXPORTS_DIR: Final[Path] = PROJECT_ROOT / "exports"

# Ensure critical runtime directories exist at import time so downstream
# modules (logger, config loader) never have to worry about FileNotFoundError
# for the directories themselves.
for _directory in (ASSETS_DIR, ICONS_DIR, IMAGES_DIR, THEMES_DIR,
                    CONFIG_DIR, LOGS_DIR, EXPORTS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)


# ============================================================
# COLOR PALETTE — Industrial Dark Theme
# ============================================================

@dataclass(frozen=True)
class Palette:
    """Industrial dark-theme color palette (hex strings for CustomTkinter)."""

    # --- Base surfaces (background layers, darkest to lightest) ---
    bg_base: str = "#0D1117"          # Root window background
    bg_surface: str = "#131A22"       # Sidebar / topbar background
    bg_card: str = "#1B232C"          # Card / panel background
    bg_card_hover: str = "#222C37"    # Card hover state
    bg_input: str = "#0F151C"         # Entry / dropdown background
    bg_elevated: str = "#26313D"      # Modals, tooltips, elevated surfaces

    # --- Borders / dividers ---
    border: str = "#2A3541"
    border_light: str = "#3A4855"
    divider: str = "#1E2830"

    # --- Brand / accent ---
    accent: str = "#00B4D8"           # Primary accent (cyan) — buttons, active nav
    accent_hover: str = "#00D4FF"
    accent_pressed: str = "#0090AD"
    accent_soft: str = "#0E3440"      # Accent background tint (chips, active bg)

    # --- Status colors ---
    success: str = "#2ECC71"
    success_soft: str = "#123A26"
    warning: str = "#F5A623"
    warning_soft: str = "#3A2C0E"
    error: str = "#E74C3C"
    error_soft: str = "#3A1512"
    info: str = "#5DADE2"
    info_soft: str = "#12283A"

    # --- Emergency / critical ---
    emergency: str = "#FF1E3C"
    emergency_glow: str = "#FF5C72"

    # --- Text ---
    text_primary: str = "#EAF2F8"
    text_secondary: str = "#9FB0C0"
    text_muted: str = "#647587"
    text_disabled: str = "#3E4B58"
    text_on_accent: str = "#02141A"

    # --- Live / motion indicators ---
    live_dot: str = "#2ECC71"
    live_dot_idle: str = "#647587"
    live_dot_pulse: str = "#00D4FF"

    # --- Graph / chart series (system health, sliders) ---
    chart_line_1: str = "#00D4FF"
    chart_line_2: str = "#2ECC71"
    chart_line_3: str = "#F5A623"
    chart_fill_alpha: str = "#0E3440"


PALETTE: Final[Palette] = Palette()


# ============================================================
# TYPOGRAPHY
# ============================================================

@dataclass(frozen=True)
class Typography:
    """Font families and the size/weight scale used across the app."""

    font_family: str = "Segoe UI"
    font_family_mono: str = "Consolas"

    size_display: int = 28
    size_h1: int = 22
    size_h2: int = 18
    size_h3: int = 15
    size_body: int = 13
    size_small: int = 12
    size_caption: int = 11
    size_mono: int = 12

    weight_bold: str = "bold"
    weight_normal: str = "normal"


TYPOGRAPHY: Final[Typography] = Typography()


# ============================================================
# SPACING / SIZING TOKENS
# ============================================================

@dataclass(frozen=True)
class Sizing:
    """Layout spacing, radii, and fixed component dimensions."""

    # Corner radii
    radius_sm: int = 6
    radius_md: int = 12
    radius_lg: int = 18
    radius_pill: int = 999

    # Spacing scale
    space_xs: int = 4
    space_sm: int = 8
    space_md: int = 16
    space_lg: int = 24
    space_xl: int = 32

    # Component dimensions
    sidebar_width: int = 220
    sidebar_width_collapsed: int = 72
    topbar_height: int = 56
    statusbar_height: int = 32
    card_min_height: int = 140
    button_height: int = 40
    button_height_sm: int = 32
    input_height: int = 36
    icon_size: int = 20
    icon_size_lg: int = 28

    # Border widths
    border_width: int = 1
    border_width_focus: int = 2


SIZING: Final[Sizing] = Sizing()


# ============================================================
# ANIMATION TIMING (milliseconds)
# ============================================================

@dataclass(frozen=True)
class AnimationTiming:
    fast: int = 100
    normal: int = 200
    slow: int = 350
    page_transition: int = 250
    pulse_interval: int = 800
    connection_spinner_interval: int = 80
    toast_duration: int = 3500


ANIMATION: Final[AnimationTiming] = AnimationTiming()


# ============================================================
# NAVIGATION PAGES
# ============================================================

class Page(str, Enum):
    """Identifiers for every sidebar-navigable page."""

    DASHBOARD = "dashboard"
    ROBOT = "robot"
    CAMERA = "camera"
    LOGS = "logs"
    HISTORY = "history"
    CALIBRATION = "calibration"
    SETTINGS = "settings"
    ABOUT = "about"


PAGE_LABELS: Final[dict[Page, str]] = {
    Page.DASHBOARD: "Dashboard",
    Page.ROBOT: "Robot",
    Page.CAMERA: "Camera",
    Page.LOGS: "Logs",
    Page.HISTORY: "History",
    Page.CALIBRATION: "Calibration",
    Page.SETTINGS: "Settings",
    Page.ABOUT: "About",
}

PAGE_ICONS: Final[dict[Page, str]] = {
    Page.DASHBOARD: "dashboard.png",
    Page.ROBOT: "robot.png",
    Page.CAMERA: "camera.png",
    Page.LOGS: "logs.png",
    Page.HISTORY: "history.png",
    Page.CALIBRATION: "calibration.png",
    Page.SETTINGS: "settings.png",
    Page.ABOUT: "about.png",
}


# ============================================================
# CONNECTION / STATUS ENUMS
# ============================================================

class ConnectionStatus(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    TIMEOUT = "timeout"
    ERROR = "error"


CONNECTION_STATUS_COLOR: Final[dict[ConnectionStatus, str]] = {
    ConnectionStatus.DISCONNECTED: PALETTE.text_muted,
    ConnectionStatus.CONNECTING: PALETTE.warning,
    ConnectionStatus.CONNECTED: PALETTE.success,
    ConnectionStatus.RECONNECTING: PALETTE.warning,
    ConnectionStatus.TIMEOUT: PALETTE.error,
    ConnectionStatus.ERROR: PALETTE.error,
}

CONNECTION_STATUS_LABEL: Final[dict[ConnectionStatus, str]] = {
    ConnectionStatus.DISCONNECTED: "Disconnected",
    ConnectionStatus.CONNECTING: "Connecting…",
    ConnectionStatus.CONNECTED: "Connected",
    ConnectionStatus.RECONNECTING: "Reconnecting…",
    ConnectionStatus.TIMEOUT: "Timeout",
    ConnectionStatus.ERROR: "Connection Error",
}


class RobotState(str, Enum):
    IDLE = "idle"
    MOVING = "moving"
    HOMING = "homing"
    PICKING = "picking"
    PLACING = "placing"
    PAUSED = "paused"
    ERROR = "error"
    EMERGENCY_STOPPED = "emergency_stopped"


ROBOT_STATE_COLOR: Final[dict[RobotState, str]] = {
    RobotState.IDLE: PALETTE.text_secondary,
    RobotState.MOVING: PALETTE.accent,
    RobotState.HOMING: PALETTE.info,
    RobotState.PICKING: PALETTE.warning,
    RobotState.PLACING: PALETTE.warning,
    RobotState.PAUSED: PALETTE.warning,
    RobotState.ERROR: PALETTE.error,
    RobotState.EMERGENCY_STOPPED: PALETTE.emergency,
}

ROBOT_STATE_LABEL: Final[dict[RobotState, str]] = {
    RobotState.IDLE: "Idle",
    RobotState.MOVING: "Moving",
    RobotState.HOMING: "Homing",
    RobotState.PICKING: "Picking",
    RobotState.PLACING: "Placing",
    RobotState.PAUSED: "Paused",
    RobotState.ERROR: "Error",
    RobotState.EMERGENCY_STOPPED: "EMERGENCY STOPPED",
}


class CameraStatus(str, Enum):
    OFFLINE = "offline"
    INITIALIZING = "initializing"
    LIVE = "live"
    ERROR = "error"


CAMERA_STATUS_COLOR: Final[dict[CameraStatus, str]] = {
    CameraStatus.OFFLINE: PALETTE.text_muted,
    CameraStatus.INITIALIZING: PALETTE.warning,
    CameraStatus.LIVE: PALETTE.success,
    CameraStatus.ERROR: PALETTE.error,
}


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


LOG_LEVEL_COLOR: Final[dict[LogLevel, str]] = {
    LogLevel.DEBUG: PALETTE.text_muted,
    LogLevel.INFO: PALETTE.info,
    LogLevel.WARNING: PALETTE.warning,
    LogLevel.ERROR: PALETTE.error,
    LogLevel.CRITICAL: PALETTE.emergency,
}


class CommandStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


COMMAND_STATUS_COLOR: Final[dict[CommandStatus, str]] = {
    CommandStatus.QUEUED: PALETTE.text_muted,
    CommandStatus.RUNNING: PALETTE.accent,
    CommandStatus.SUCCESS: PALETTE.success,
    CommandStatus.FAILED: PALETTE.error,
    CommandStatus.CANCELLED: PALETTE.warning,
}


class Axis(str, Enum):
    X_POS = "x_pos"
    X_NEG = "x_neg"
    Y_POS = "y_pos"
    Y_NEG = "y_neg"
    Z_POS = "z_pos"
    Z_NEG = "z_neg"
    R_POS = "r_pos"
    R_NEG = "r_neg"


class MotionCommand(str, Enum):
    """High-level motion command identifiers sent to the robot layer."""

    JOG = "JOG"
    MOVE_TO = "MOVE_TO"
    HOME = "HOME"
    PICK = "PICK"
    PLACE = "PLACE"
    RESET = "RESET"
    STOP = "STOP"
    EMERGENCY_STOP = "EMERGENCY_STOP"
    SET_SPEED = "SET_SPEED"
    SET_ACCELERATION = "SET_ACCELERATION"
    SET_ROTATION = "SET_ROTATION"
    SET_GRIP_FORCE = "SET_GRIP_FORCE"


# ============================================================
# SERIAL / ROBOT COMMUNICATION DEFAULTS
# ============================================================

@dataclass(frozen=True)
class SerialDefaults:
    baud_rates: tuple[int, ...] = (9600, 19200, 38400, 57600, 115200, 250000)
    default_baud_rate: int = 115200
    timeout_seconds: float = 2.0
    write_timeout_seconds: float = 2.0
    connect_retry_attempts: int = 3
    connect_retry_delay_seconds: float = 1.5
    reconnect_interval_seconds: float = 5.0
    port_scan_interval_seconds: float = 3.0
    line_terminator: str = "\n"
    handshake_command: str = "PING"
    handshake_expected_reply: str = "PONG"


SERIAL_DEFAULTS: Final[SerialDefaults] = SerialDefaults()


# ============================================================
# ROBOT MOTION LIMITS (Dobot Magician-class workspace, mm / deg)
# ============================================================

@dataclass(frozen=True)
class MotionLimits:
    x_min: float = -320.0
    x_max: float = 320.0
    y_min: float = -320.0
    y_max: float = 320.0
    z_min: float = -150.0
    z_max: float = 150.0
    r_min: float = -180.0
    r_max: float = 180.0

    joint_min_deg: float = -180.0
    joint_max_deg: float = 180.0

    speed_min_percent: int = 1
    speed_max_percent: int = 100
    speed_default_percent: int = 50

    acceleration_min_percent: int = 1
    acceleration_max_percent: int = 100
    acceleration_default_percent: int = 50

    rotation_min_deg: float = -180.0
    rotation_max_deg: float = 180.0
    rotation_default_deg: float = 0.0

    grip_force_min_percent: int = 0
    grip_force_max_percent: int = 100
    grip_force_default_percent: int = 40

    jog_step_mm: float = 5.0
    home_position: tuple[float, float, float, float] = (200.0, 0.0, 0.0, 0.0)


MOTION_LIMITS: Final[MotionLimits] = MotionLimits()


# ============================================================
# CAMERA DEFAULTS
# ============================================================

@dataclass(frozen=True)
class CameraDefaults:
    default_device_index: int = 0
    frame_width: int = 960
    frame_height: int = 540
    target_fps: int = 30
    max_scan_devices: int = 5

    brightness_min: int = 0
    brightness_max: int = 100
    brightness_default: int = 50

    contrast_min: int = 0
    contrast_max: int = 100
    contrast_default: int = 50

    exposure_min: int = -13
    exposure_max: int = 0
    exposure_default: int = -6

    snapshot_format: str = "png"
    video_format: str = "mp4"
    video_codec: str = "mp4v"

    grid_overlay_divisions: int = 8


CAMERA_DEFAULTS: Final[CameraDefaults] = CameraDefaults()


# ============================================================
# SYSTEM HEALTH THRESHOLDS
# ============================================================

@dataclass(frozen=True)
class HealthThresholds:
    temperature_warn_c: float = 55.0
    temperature_critical_c: float = 70.0
    voltage_min_v: float = 11.0
    voltage_max_v: float = 13.0
    voltage_nominal_v: float = 12.0


HEALTH_THRESHOLDS: Final[HealthThresholds] = HealthThresholds()


# ============================================================
# LOGGING / HISTORY DEFAULTS
# ============================================================

@dataclass(frozen=True)
class LoggingDefaults:
    max_console_lines: int = 500
    max_history_entries: int = 2000
    log_rotation_max_bytes: int = 5 * 1024 * 1024  # 5 MB
    log_rotation_backup_count: int = 5
    csv_header: tuple[str, ...] = (
        "timestamp", "command", "parameters", "status",
        "duration_ms", "message",
    )
    timestamp_format: str = "%Y-%m-%d %H:%M:%S"


LOGGING_DEFAULTS: Final[LoggingDefaults] = LoggingDefaults()


# ============================================================
# SUPPORTED UI LANGUAGES (Settings > Language)
# ============================================================

SUPPORTED_LANGUAGES: Final[dict[str, str]] = {
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "zh": "中文",
}
DEFAULT_LANGUAGE: Final[str] = "en"


# ============================================================
# KEYBOARD SHORTCUTS (Movement / Global)
# ============================================================

KEYBOARD_SHORTCUTS: Final[dict[str, str]] = {
    "w": Axis.Y_POS.value,
    "s": Axis.Y_NEG.value,
    "a": Axis.X_NEG.value,
    "d": Axis.X_POS.value,
    "q": Axis.Z_POS.value,
    "e": Axis.Z_NEG.value,
    "z": Axis.R_NEG.value,
    "c": Axis.R_POS.value,
    "space": MotionCommand.STOP.value,
    "Escape": MotionCommand.EMERGENCY_STOP.value,
    "h": MotionCommand.HOME.value,
}
