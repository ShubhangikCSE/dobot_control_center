"""
vision.py
=========
Small OpenCV/Pillow helper functions that sit between the raw camera
frames produced by `camera.CameraManager` and the CustomTkinter widgets
that display them — color-space conversion, brightness/contrast
adjustment previews, crosshair/overlay drawing, and CTkImage building.
"""

from __future__ import annotations

from typing import Optional

import cv2
import numpy as np
from PIL import Image

try:
    import customtkinter as ctk
except ImportError:  # pragma: no cover - allows headless import for testing
    ctk = None  # type: ignore

from utils.constants import CAMERA_DEFAULTS


def bgr_to_rgb(frame: np.ndarray) -> np.ndarray:
    """OpenCV frames are BGR; Pillow/Tk expect RGB."""
    return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)


def frame_to_pil(frame: np.ndarray) -> Image.Image:
    """Convert a raw OpenCV BGR frame into a PIL Image."""
    return Image.fromarray(bgr_to_rgb(frame))


def frame_to_ctk_image(frame: np.ndarray, size: Optional[tuple[int, int]] = None):
    """Convert a raw OpenCV frame into a CTkImage ready for a CTkLabel."""
    if ctk is None:
        raise RuntimeError("customtkinter is not available in this environment")
    pil_image = frame_to_pil(frame)
    target_size = size or (CAMERA_DEFAULTS.frame_width, CAMERA_DEFAULTS.frame_height)
    return ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=target_size)


def apply_brightness_contrast(frame: np.ndarray, brightness: int, contrast: int) -> np.ndarray:
    """
    Apply a software brightness/contrast preview adjustment (0-100 scale each,
    50 = neutral). Used when the physical device doesn't expose these controls
    directly via cv2.VideoCapture.set().
    """
    b = (brightness - 50) * 2.55  # -127..127
    c = (contrast - 50) * 2.55    # -127..127
    f = 131 * (c + 127) / (127 * (131 - c)) if c != -127 else 1.0
    adjusted = cv2.addWeighted(frame, f, frame, 0, b - (f - 1) * 128)
    return np.clip(adjusted, 0, 255).astype(np.uint8)


def draw_crosshair(frame: np.ndarray, x: int, y: int, color: tuple[int, int, int] = (0, 180, 216),
                    size: int = 14, thickness: int = 2) -> np.ndarray:
    """Draw a crosshair marker at a pixel location, e.g. for calibration points."""
    cv2.line(frame, (x - size, y), (x + size, y), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x, y - size), (x, y + size), color, thickness, cv2.LINE_AA)
    cv2.circle(frame, (x, y), size // 2, color, thickness, cv2.LINE_AA)
    return frame


def draw_status_banner(frame: np.ndarray, text: str, color: tuple[int, int, int] = (231, 76, 60)) -> np.ndarray:
    """Draw a translucent status banner across the top of a frame (e.g. 'NO SIGNAL')."""
    overlay = frame.copy()
    h, w = frame.shape[:2]
    cv2.rectangle(overlay, (0, 0), (w, 36), color, -1)
    frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)
    cv2.putText(frame, text, (12, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return frame


def blank_frame(width: int = CAMERA_DEFAULTS.frame_width,
                 height: int = CAMERA_DEFAULTS.frame_height,
                 text: str = "NO CAMERA SIGNAL") -> np.ndarray:
    """Produce a placeholder frame shown before a camera is connected."""
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (13, 17, 23)  # matches PALETTE.bg_base
    text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
    x = (width - text_size[0]) // 2
    y = (height + text_size[1]) // 2
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (100, 117, 135), 2, cv2.LINE_AA)
    return frame
