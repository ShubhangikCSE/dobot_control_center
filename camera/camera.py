"""
camera.py
=========
Threaded OpenCV camera capture manager. Runs its own capture thread so
the GUI never blocks on `cv2.VideoCapture.read()`, and exposes the latest
frame plus a live FPS counter to the Camera page via a callback. Also
handles snapshot export, MP4 recording, and brightness/contrast/exposure
adjustment where the connected device supports it.
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

from utils.constants import CAMERA_DEFAULTS, CameraStatus, EXPORTS_DIR
from utils.helpers import unique_export_path
from utils.logger import get_logger

logger = get_logger(__name__)

FrameCallback = Callable[[np.ndarray], None]
StatusCallback = Callable[[CameraStatus, str], None]


def scan_camera_devices(max_devices: int = CAMERA_DEFAULTS.max_scan_devices) -> list[int]:
    """Probe device indices 0..max_devices-1 and return the ones that open successfully."""
    available: list[int] = []
    for index in range(max_devices):
        cap = cv2.VideoCapture(index)
        if cap is not None and cap.isOpened():
            available.append(index)
            cap.release()
    return available


class CameraManager:
    """Owns the OpenCV capture device and a background frame-grab thread."""

    def __init__(self) -> None:
        self._capture: Optional[cv2.VideoCapture] = None
        self._device_index: int = CAMERA_DEFAULTS.default_device_index

        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        self._latest_frame: Optional[np.ndarray] = None
        self._frame_lock = threading.Lock()

        self._frame_callbacks: list[FrameCallback] = []
        self._status_callbacks: list[StatusCallback] = []

        self._status: CameraStatus = CameraStatus.OFFLINE
        self._fps: float = 0.0
        self._recording = False
        self._video_writer: Optional[cv2.VideoWriter] = None

        self._grid_overlay_enabled = False

    # ---------------------------------------------------------
    # Callback registration
    # ---------------------------------------------------------

    def on_frame(self, callback: FrameCallback) -> None:
        self._frame_callbacks.append(callback)

    def on_status_change(self, callback: StatusCallback) -> None:
        self._status_callbacks.append(callback)

    def _emit_status(self, status: CameraStatus, message: str = "") -> None:
        self._status = status
        logger.info("Camera status -> %s (%s)", status.value, message)
        for cb in self._status_callbacks:
            try:
                cb(status, message)
            except Exception:
                logger.exception("Camera status callback raised an exception")

    @property
    def status(self) -> CameraStatus:
        return self._status

    @property
    def fps(self) -> float:
        return self._fps

    # ---------------------------------------------------------
    # Lifecycle
    # ---------------------------------------------------------

    def start(self, device_index: int = CAMERA_DEFAULTS.default_device_index) -> None:
        self.stop()
        self._device_index = device_index
        self._stop_event.clear()
        self._emit_status(CameraStatus.INITIALIZING, f"Opening device {device_index}")
        self._thread = threading.Thread(target=self._run, name="CameraWorker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._release_capture()
        self._emit_status(CameraStatus.OFFLINE, "Camera stopped")

    def _release_capture(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
        if self._video_writer is not None:
            self._video_writer.release()
            self._video_writer = None
            self._recording = False

    def _run(self) -> None:
        self._capture = cv2.VideoCapture(self._device_index)
        if not self._capture.isOpened():
            self._emit_status(CameraStatus.ERROR, f"Unable to open camera {self._device_index}")
            return

        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_DEFAULTS.frame_width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_DEFAULTS.frame_height)
        self._capture.set(cv2.CAP_PROP_FPS, CAMERA_DEFAULTS.target_fps)

        self._emit_status(CameraStatus.LIVE, f"Streaming from device {self._device_index}")

        frame_count = 0
        fps_timer = time.perf_counter()

        while not self._stop_event.is_set():
            ok, frame = self._capture.read()
            if not ok or frame is None:
                self._emit_status(CameraStatus.ERROR, "Frame grab failed")
                time.sleep(0.5)
                continue

            if self._grid_overlay_enabled:
                frame = self._draw_grid(frame)

            with self._frame_lock:
                self._latest_frame = frame

            if self._recording and self._video_writer is not None:
                self._video_writer.write(frame)

            for cb in self._frame_callbacks:
                try:
                    cb(frame)
                except Exception:
                    logger.exception("Frame callback raised an exception")

            frame_count += 1
            elapsed = time.perf_counter() - fps_timer
            if elapsed >= 1.0:
                self._fps = frame_count / elapsed
                frame_count = 0
                fps_timer = time.perf_counter()

            time.sleep(max(0.0, 1.0 / CAMERA_DEFAULTS.target_fps))

        self._release_capture()

    # ---------------------------------------------------------
    # Frame access / adjustments
    # ---------------------------------------------------------

    def get_latest_frame(self) -> Optional[np.ndarray]:
        with self._frame_lock:
            return None if self._latest_frame is None else self._latest_frame.copy()

    def set_brightness(self, value: int) -> None:
        if self._capture:
            self._capture.set(cv2.CAP_PROP_BRIGHTNESS, value)

    def set_contrast(self, value: int) -> None:
        if self._capture:
            self._capture.set(cv2.CAP_PROP_CONTRAST, value)

    def set_exposure(self, value: int) -> None:
        if self._capture:
            self._capture.set(cv2.CAP_PROP_EXPOSURE, value)

    def set_grid_overlay(self, enabled: bool) -> None:
        self._grid_overlay_enabled = enabled

    @staticmethod
    def _draw_grid(frame: np.ndarray) -> np.ndarray:
        h, w = frame.shape[:2]
        divisions = CAMERA_DEFAULTS.grid_overlay_divisions
        color = (0, 180, 216)
        for i in range(1, divisions):
            x = int(w * i / divisions)
            y = int(h * i / divisions)
            cv2.line(frame, (x, 0), (x, h), color, 1, cv2.LINE_AA)
            cv2.line(frame, (0, y), (w, y), color, 1, cv2.LINE_AA)
        return frame

    # ---------------------------------------------------------
    # Snapshot / recording
    # ---------------------------------------------------------

    def take_snapshot(self, destination_dir: Path = EXPORTS_DIR) -> Optional[Path]:
        frame = self.get_latest_frame()
        if frame is None:
            logger.warning("Snapshot requested but no frame is available")
            return None
        target = unique_export_path(destination_dir, "snapshot", CAMERA_DEFAULTS.snapshot_format)
        cv2.imwrite(str(target), frame)
        logger.info("Snapshot saved to %s", target)
        return target

    def start_recording(self, destination_dir: Path = EXPORTS_DIR) -> Optional[Path]:
        if self._capture is None or self._recording:
            return None
        frame = self.get_latest_frame()
        if frame is None:
            logger.warning("Cannot start recording: no frame available yet")
            return None
        h, w = frame.shape[:2]
        target = unique_export_path(destination_dir, "recording", CAMERA_DEFAULTS.video_format)
        fourcc = cv2.VideoWriter_fourcc(*CAMERA_DEFAULTS.video_codec)
        self._video_writer = cv2.VideoWriter(str(target), fourcc, CAMERA_DEFAULTS.target_fps, (w, h))
        self._recording = True
        logger.info("Recording started -> %s", target)
        return target

    def stop_recording(self) -> None:
        self._recording = False
        if self._video_writer is not None:
            self._video_writer.release()
            self._video_writer = None
        logger.info("Recording stopped")

    @property
    def is_recording(self) -> bool:
        return self._recording
