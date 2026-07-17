"""
calibration.py
===============
Stores and computes the pixel-to-millimeter mapping used to translate a
point clicked on the live camera feed into real-world robot coordinates.
Calibration is done with a simple two-point (or four-point homography)
method: the operator marks known reference points in both pixel space
and robot space, and this module solves for the transform.

Persisted to config/camera_calibration.json so a calibration only has to
be performed once per physical camera/workspace setup.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from utils.constants import CONFIG_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

CALIBRATION_FILE: Path = CONFIG_DIR / "camera_calibration.json"


@dataclass
class CalibrationPoint:
    pixel_x: float
    pixel_y: float
    robot_x: float
    robot_y: float


@dataclass
class CalibrationData:
    points: list[CalibrationPoint] = field(default_factory=list)
    homography: Optional[list[list[float]]] = None  # 3x3 matrix, row-major

    def to_dict(self) -> dict:
        return {
            "points": [p.__dict__ for p in self.points],
            "homography": self.homography,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CalibrationData":
        points = [CalibrationPoint(**p) for p in data.get("points", [])]
        return cls(points=points, homography=data.get("homography"))


class CalibrationManager:
    """Computes and persists the pixel-space -> robot-space homography."""

    MIN_POINTS_REQUIRED = 4

    def __init__(self, path: Path = CALIBRATION_FILE) -> None:
        self.path = path
        self.data: CalibrationData = self._load()

    def _load(self) -> CalibrationData:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    return CalibrationData.from_dict(json.load(f))
            except (OSError, json.JSONDecodeError) as exc:
                logger.warning("Failed to load calibration data: %s", exc)
        return CalibrationData()

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data.to_dict(), f, indent=4)
        logger.info("Camera calibration saved to %s", self.path)

    def add_point(self, pixel_x: float, pixel_y: float, robot_x: float, robot_y: float) -> None:
        self.data.points.append(CalibrationPoint(pixel_x, pixel_y, robot_x, robot_y))
        logger.info(
            "Added calibration point: pixel(%.1f, %.1f) -> robot(%.2f, %.2f)",
            pixel_x, pixel_y, robot_x, robot_y,
        )

    def clear_points(self) -> None:
        self.data.points.clear()
        self.data.homography = None

    @property
    def is_calibrated(self) -> bool:
        return self.data.homography is not None

    def compute_homography(self) -> bool:
        """Solve for the homography matrix once enough points are collected."""
        if len(self.data.points) < self.MIN_POINTS_REQUIRED:
            logger.warning(
                "Need at least %d calibration points, have %d",
                self.MIN_POINTS_REQUIRED, len(self.data.points),
            )
            return False

        try:
            import cv2
            src = np.array([[p.pixel_x, p.pixel_y] for p in self.data.points], dtype=np.float32)
            dst = np.array([[p.robot_x, p.robot_y] for p in self.data.points], dtype=np.float32)
            matrix, _ = cv2.findHomography(src, dst, method=0)
            if matrix is None:
                logger.error("Homography computation failed")
                return False
            self.data.homography = matrix.tolist()
            self.save()
            logger.info("Camera calibration solved successfully")
            return True
        except Exception:
            logger.exception("Error computing homography")
            return False

    def pixel_to_robot(self, pixel_x: float, pixel_y: float) -> Optional[tuple[float, float]]:
        """Map a pixel coordinate to robot X/Y using the solved homography."""
        if not self.data.homography:
            return None
        matrix = np.array(self.data.homography, dtype=np.float64)
        point = np.array([pixel_x, pixel_y, 1.0], dtype=np.float64)
        result = matrix @ point
        if result[2] == 0:
            return None
        return float(result[0] / result[2]), float(result[1] / result[2])
