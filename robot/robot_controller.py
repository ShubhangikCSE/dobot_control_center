"""
robot_controller.py
====================
The single object the GUI talks to for anything robot-related. It owns:
  - The SerialManager (connection) and MovementController (command builder)
  - Live robot state: position, joints, connection/robot status, health
  - A rolling in-memory command queue/history plus durable CSV logging
  - An observer API so any number of GUI widgets can subscribe to state
    changes without polling

All GUI-facing callbacks are invoked from whichever thread produced the
event (usually the serial worker thread); the GUI layer is responsible
for marshalling back onto the Tk main thread via `.after()`.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from utils.constants import (
    ConnectionStatus,
    CommandStatus,
    HEALTH_THRESHOLDS,
    MOTION_LIMITS,
    RobotState,
    SERIAL_DEFAULTS,
)
from utils.csv_logger import CsvLogger
from utils.helpers import Stopwatch, generate_id, now_timestamp
from utils.logger import get_logger
from robot.kinematics import CartesianPoint, JointAngles, forward_kinematics
from robot.movement import MovementController
from robot.serial_manager import SerialManager, list_available_ports, PortInfo

logger = get_logger(__name__)

StateCallback = Callable[["RobotSnapshot"], None]


@dataclass
class HistoryEntry:
    entry_id: str
    timestamp: str
    command: str
    parameters: str
    status: CommandStatus
    duration_ms: float
    message: str = ""


@dataclass
class RobotSnapshot:
    """Immutable-in-spirit snapshot of everything the GUI needs to render."""

    connection_status: ConnectionStatus = ConnectionStatus.DISCONNECTED
    robot_state: RobotState = RobotState.IDLE

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    r: float = 0.0

    j1: float = 0.0
    j2: float = 0.0
    j3: float = 0.0
    j4: float = 0.0

    speed_percent: int = MOTION_LIMITS.speed_default_percent
    acceleration_percent: int = MOTION_LIMITS.acceleration_default_percent
    rotation_deg: float = MOTION_LIMITS.rotation_default_deg
    grip_force_percent: int = MOTION_LIMITS.grip_force_default_percent

    temperature_c: float = 32.0
    voltage_v: float = HEALTH_THRESHOLDS.voltage_nominal_v

    port: str = ""
    baud_rate: int = SERIAL_DEFAULTS.default_baud_rate

    queue_length: int = 0


class RobotController:
    """Facade coordinating serial I/O, movement, state, and history."""

    def __init__(self) -> None:
        self._serial = SerialManager()
        self._movement = MovementController(self._serial)
        self._csv_logger = CsvLogger()

        self._state_lock = threading.Lock()
        self._snapshot = RobotSnapshot()

        self._history: list[HistoryEntry] = []
        self._history_lock = threading.Lock()
        self._history_cursor: int = -1  # For undo/redo

        self._observers: list[StateCallback] = []
        self._pending_stopwatches: dict[str, Stopwatch] = {}

        self._serial.on_status_change(self._handle_connection_status)
        self._serial.on_response(self._handle_response)

    # ---------------------------------------------------------
    # Observer API
    # ---------------------------------------------------------

    def subscribe(self, callback: StateCallback) -> None:
        self._observers.append(callback)

    def _notify(self) -> None:
        snapshot = self.snapshot
        for cb in self._observers:
            try:
                cb(snapshot)
            except Exception:
                logger.exception("State observer raised an exception")

    @property
    def snapshot(self) -> RobotSnapshot:
        with self._state_lock:
            # Shallow copy is sufficient — RobotSnapshot fields are all primitives.
            return RobotSnapshot(**self._snapshot.__dict__)

    # ---------------------------------------------------------
    # Connection management
    # ---------------------------------------------------------

    @staticmethod
    def available_ports() -> list[PortInfo]:
        return list_available_ports()

    def connect(self, port: str, baud_rate: int = SERIAL_DEFAULTS.default_baud_rate) -> None:
        with self._state_lock:
            self._snapshot.port = port
            self._snapshot.baud_rate = baud_rate
        self._serial.connect(port, baud_rate)

    def disconnect(self) -> None:
        self._serial.disconnect()

    def reconnect(self) -> None:
        self._serial.reconnect()

    def _handle_connection_status(self, status: ConnectionStatus, message: str) -> None:
        with self._state_lock:
            self._snapshot.connection_status = status
            if status in (ConnectionStatus.DISCONNECTED, ConnectionStatus.ERROR):
                self._snapshot.robot_state = RobotState.IDLE
        self._notify()

    # ---------------------------------------------------------
    # Command execution + history
    # ---------------------------------------------------------

    def _record_start(self, command: str, parameters: str) -> str:
        entry_id = generate_id()
        self._pending_stopwatches[entry_id] = Stopwatch().__enter__()
        with self._history_lock:
            entry = HistoryEntry(
                entry_id=entry_id,
                timestamp=now_timestamp(),
                command=command,
                parameters=parameters,
                status=CommandStatus.RUNNING,
                duration_ms=0.0,
            )
            self._history.append(entry)
            self._history_cursor = len(self._history) - 1
        with self._state_lock:
            self._snapshot.queue_length += 1
        self._notify()
        return entry_id

    def _record_finish(self, entry_id: str, status: CommandStatus, message: str = "") -> None:
        stopwatch = self._pending_stopwatches.pop(entry_id, None)
        duration_ms = 0.0
        if stopwatch is not None:
            stopwatch.__exit__()
            duration_ms = stopwatch.elapsed_ms

        with self._history_lock:
            for entry in reversed(self._history):
                if entry.entry_id == entry_id:
                    entry.status = status
                    entry.duration_ms = duration_ms
                    entry.message = message
                    self._csv_logger.log_command(
                        command=entry.command,
                        parameters=entry.parameters,
                        status=status.value,
                        duration_ms=duration_ms,
                        message=message,
                        timestamp=entry.timestamp,
                    )
                    break

        with self._state_lock:
            self._snapshot.queue_length = max(0, self._snapshot.queue_length - 1)
        self._notify()

    def _handle_response(self, command: str, response: str) -> None:
        logger.debug("Response for '%s': %s", command, response)
        # Best-effort: mark the most recent RUNNING entry for this command as done.
        with self._history_lock:
            for entry in reversed(self._history):
                if entry.command == command.split(" ")[0] and entry.status == CommandStatus.RUNNING:
                    entry_id = entry.entry_id
                    break
            else:
                return
        status = CommandStatus.SUCCESS if response else CommandStatus.FAILED
        self._record_finish(entry_id, status, response)

    # ---------------------------------------------------------
    # Motion command wrappers (each records history + updates state)
    # ---------------------------------------------------------

    def jog(self, axis) -> None:
        entry_id = self._record_start("JOG", str(axis))
        with self._state_lock:
            self._snapshot.robot_state = RobotState.MOVING
        self._notify()
        self._movement.jog(axis)
        self._record_finish(entry_id, CommandStatus.SUCCESS)

    def move_to(self, x: float, y: float, z: float, r: float = 0.0) -> None:
        entry_id = self._record_start("MOVE_TO", f"X{x:.2f} Y{y:.2f} Z{z:.2f} R{r:.2f}")
        with self._state_lock:
            self._snapshot.robot_state = RobotState.MOVING
            self._snapshot.x, self._snapshot.y = x, y
            self._snapshot.z, self._snapshot.r = z, r
            joints: JointAngles = self._safe_joints_for(x, y, z, r)
            self._snapshot.j1 = joints.j1_base
            self._snapshot.j2 = joints.j2_shoulder
            self._snapshot.j3 = joints.j3_elbow
            self._snapshot.j4 = joints.j4_rotation
        self._notify()
        self._movement.move_to(x, y, z, r)
        self._record_finish(entry_id, CommandStatus.SUCCESS)

    def home(self) -> None:
        entry_id = self._record_start("HOME", "")
        with self._state_lock:
            self._snapshot.robot_state = RobotState.HOMING
            hx, hy, hz, hr = MOTION_LIMITS.home_position
            self._snapshot.x, self._snapshot.y = hx, hy
            self._snapshot.z, self._snapshot.r = hz, hr
        self._notify()
        self._movement.home()
        with self._state_lock:
            self._snapshot.robot_state = RobotState.IDLE
        self._record_finish(entry_id, CommandStatus.SUCCESS)
        self._notify()

    def pick(self) -> None:
        entry_id = self._record_start("PICK", "")
        with self._state_lock:
            self._snapshot.robot_state = RobotState.PICKING
        self._notify()
        self._movement.pick()
        self._record_finish(entry_id, CommandStatus.SUCCESS)

    def place(self) -> None:
        entry_id = self._record_start("PLACE", "")
        with self._state_lock:
            self._snapshot.robot_state = RobotState.PLACING
        self._notify()
        self._movement.place()
        self._record_finish(entry_id, CommandStatus.SUCCESS)

    def reset(self) -> None:
        entry_id = self._record_start("RESET", "")
        self._movement.reset()
        with self._state_lock:
            self._snapshot.robot_state = RobotState.IDLE
        self._record_finish(entry_id, CommandStatus.SUCCESS)
        self._notify()

    def stop(self) -> None:
        entry_id = self._record_start("STOP", "")
        self._movement.stop()
        with self._state_lock:
            self._snapshot.robot_state = RobotState.PAUSED
        self._record_finish(entry_id, CommandStatus.SUCCESS)
        self._notify()

    def emergency_stop(self) -> None:
        entry_id = self._record_start("EMERGENCY_STOP", "")
        self._movement.emergency_stop()
        with self._state_lock:
            self._snapshot.robot_state = RobotState.EMERGENCY_STOPPED
        self._record_finish(entry_id, CommandStatus.SUCCESS, "Emergency stop engaged")
        self._notify()

    @staticmethod
    def _safe_joints_for(x: float, y: float, z: float, r: float) -> JointAngles:
        from robot.kinematics import inverse_kinematics, KinematicsError
        try:
            return inverse_kinematics(CartesianPoint(x, y, z, r))
        except KinematicsError:
            return JointAngles(0.0, 0.0, 0.0, r)

    # ---------------------------------------------------------
    # Parameter setters
    # ---------------------------------------------------------

    def set_speed(self, percent: int) -> None:
        with self._state_lock:
            self._snapshot.speed_percent = percent
        self._movement.set_speed(percent)
        self._notify()

    def set_acceleration(self, percent: int) -> None:
        with self._state_lock:
            self._snapshot.acceleration_percent = percent
        self._movement.set_acceleration(percent)
        self._notify()

    def set_rotation(self, degrees: float) -> None:
        with self._state_lock:
            self._snapshot.rotation_deg = degrees
        self._movement.set_rotation(degrees)
        self._notify()

    def set_grip_force(self, percent: int) -> None:
        with self._state_lock:
            self._snapshot.grip_force_percent = percent
        self._movement.set_grip_force(percent)
        self._notify()

    # ---------------------------------------------------------
    # History / undo-redo
    # ---------------------------------------------------------

    def history(self, limit: Optional[int] = None) -> list[HistoryEntry]:
        with self._history_lock:
            items = list(self._history)
        return items[-limit:] if limit else items

    def undo(self) -> Optional[HistoryEntry]:
        with self._history_lock:
            if self._history_cursor < 0:
                return None
            entry = self._history[self._history_cursor]
            self._history_cursor -= 1
        logger.info("Undo: %s", entry.command)
        return entry

    def redo(self) -> Optional[HistoryEntry]:
        with self._history_lock:
            if self._history_cursor + 1 >= len(self._history):
                return None
            self._history_cursor += 1
            entry = self._history[self._history_cursor]
        logger.info("Redo: %s", entry.command)
        return entry

    def export_history_csv(self):
        return self._csv_logger.export()

    def clear_history(self) -> None:
        with self._history_lock:
            self._history.clear()
            self._history_cursor = -1
        self._csv_logger.clear()
