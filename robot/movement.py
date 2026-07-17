"""
movement.py
===========
Translates high-level motion intents (jog, move-to, home, pick, place,
stop, e-stop, speed/accel/rotation/grip changes) into a simple textual
wire protocol and hands them to a `SerialManager` for transmission. The
protocol is a readable, G-code-inspired command set that a Dobot Magician
running standard firmware (or a simple Arduino/GRBL-style bridge) can
parse: e.g. `MOVE X10.00 Y0.00 Z0.00 R0.00`, `JOG X+`, `HOME`, `STOP`.

Keeping the protocol formatting isolated in this module means the rest
of the app never constructs raw command strings directly.
"""

from __future__ import annotations

from utils.constants import Axis, MOTION_LIMITS, MotionCommand
from utils.helpers import clamp
from utils.logger import get_logger
from robot.serial_manager import SerialManager

logger = get_logger(__name__)

_AXIS_JOG_TOKEN: dict[Axis, str] = {
    Axis.X_POS: "X+", Axis.X_NEG: "X-",
    Axis.Y_POS: "Y+", Axis.Y_NEG: "Y-",
    Axis.Z_POS: "Z+", Axis.Z_NEG: "Z-",
    Axis.R_POS: "R+", Axis.R_NEG: "R-",
}


class MovementController:
    """Builds and dispatches motion commands over a SerialManager."""

    def __init__(self, serial_manager: SerialManager) -> None:
        self._serial = serial_manager

    # ---------------------------------------------------------
    # Jog / discrete moves
    # ---------------------------------------------------------

    def jog(self, axis: Axis, step_mm: float = MOTION_LIMITS.jog_step_mm) -> None:
        token = _AXIS_JOG_TOKEN[axis]
        command = f"{MotionCommand.JOG.value} {token} {step_mm:.2f}"
        logger.info("Jog command: %s", command)
        self._serial.send(command)

    def move_to(self, x: float, y: float, z: float, r: float = 0.0) -> None:
        x = clamp(x, MOTION_LIMITS.x_min, MOTION_LIMITS.x_max)
        y = clamp(y, MOTION_LIMITS.y_min, MOTION_LIMITS.y_max)
        z = clamp(z, MOTION_LIMITS.z_min, MOTION_LIMITS.z_max)
        r = clamp(r, MOTION_LIMITS.r_min, MOTION_LIMITS.r_max)
        command = f"{MotionCommand.MOVE_TO.value} X{x:.2f} Y{y:.2f} Z{z:.2f} R{r:.2f}"
        logger.info("Move-to command: %s", command)
        self._serial.send(command)

    def home(self) -> None:
        logger.info("Home command issued")
        self._serial.send(MotionCommand.HOME.value)

    def pick(self) -> None:
        logger.info("Pick command issued")
        self._serial.send(MotionCommand.PICK.value)

    def place(self) -> None:
        logger.info("Place command issued")
        self._serial.send(MotionCommand.PLACE.value)

    def reset(self) -> None:
        logger.info("Reset command issued")
        self._serial.send(MotionCommand.RESET.value)

    def stop(self) -> None:
        logger.info("Stop command issued")
        self._serial.send(MotionCommand.STOP.value)

    def emergency_stop(self) -> None:
        logger.critical("EMERGENCY STOP triggered")
        self._serial.send(MotionCommand.EMERGENCY_STOP.value)

    # ---------------------------------------------------------
    # Parameter setters
    # ---------------------------------------------------------

    def set_speed(self, percent: int) -> None:
        percent = int(clamp(percent, MOTION_LIMITS.speed_min_percent, MOTION_LIMITS.speed_max_percent))
        self._serial.send(f"{MotionCommand.SET_SPEED.value} {percent}")

    def set_acceleration(self, percent: int) -> None:
        percent = int(clamp(
            percent, MOTION_LIMITS.acceleration_min_percent, MOTION_LIMITS.acceleration_max_percent
        ))
        self._serial.send(f"{MotionCommand.SET_ACCELERATION.value} {percent}")

    def set_rotation(self, degrees: float) -> None:
        degrees = clamp(degrees, MOTION_LIMITS.rotation_min_deg, MOTION_LIMITS.rotation_max_deg)
        self._serial.send(f"{MotionCommand.SET_ROTATION.value} {degrees:.2f}")

    def set_grip_force(self, percent: int) -> None:
        percent = int(clamp(
            percent, MOTION_LIMITS.grip_force_min_percent, MOTION_LIMITS.grip_force_max_percent
        ))
        self._serial.send(f"{MotionCommand.SET_GRIP_FORCE.value} {percent}")
