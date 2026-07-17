"""
serial_manager.py
==================
Thread-safe serial communication layer between the app and the physical
Dobot arm. Runs a dedicated worker thread that owns the `serial.Serial`
object exclusively (PySerial objects are not thread-safe), and exposes a
simple queue-based API to the rest of the app: `send()` enqueues a
command and returns immediately; responses and connection-state changes
are delivered via registered callbacks so the GUI thread never blocks.
"""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import serial
import serial.tools.list_ports as list_ports

from utils.constants import ConnectionStatus, SERIAL_DEFAULTS
from utils.logger import get_logger

logger = get_logger(__name__)

StatusCallback = Callable[[ConnectionStatus, str], None]
ResponseCallback = Callable[[str, str], None]  # (command, response)


@dataclass(frozen=True)
class PortInfo:
    device: str
    description: str


def list_available_ports() -> list[PortInfo]:
    """Enumerate serial ports currently visible to the OS."""
    ports = []
    for p in list_ports.comports():
        ports.append(PortInfo(device=p.device, description=p.description or "N/A"))
    return ports


class SerialManager:
    """
    Owns a background thread that manages the physical serial connection,
    a send queue, and dispatches status/response callbacks back to
    whichever thread registered them (the GUI is responsible for hopping
    back onto the Tk main thread via `.after()` inside its callback).
    """

    def __init__(self) -> None:
        self._serial: Optional[serial.Serial] = None
        self._port: str = ""
        self._baud_rate: int = SERIAL_DEFAULTS.default_baud_rate

        self._send_queue: "queue.Queue[str]" = queue.Queue()
        self._worker_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        self._status: ConnectionStatus = ConnectionStatus.DISCONNECTED
        self._status_lock = threading.Lock()

        self._status_callbacks: list[StatusCallback] = []
        self._response_callbacks: list[ResponseCallback] = []

        self._reconnect_enabled = False

    # ---------------------------------------------------------
    # Callback registration
    # ---------------------------------------------------------

    def on_status_change(self, callback: StatusCallback) -> None:
        self._status_callbacks.append(callback)

    def on_response(self, callback: ResponseCallback) -> None:
        self._response_callbacks.append(callback)

    def _emit_status(self, status: ConnectionStatus, message: str = "") -> None:
        with self._status_lock:
            self._status = status
        logger.info("Connection status -> %s (%s)", status.value, message)
        for cb in self._status_callbacks:
            try:
                cb(status, message)
            except Exception:
                logger.exception("Status callback raised an exception")

    def _emit_response(self, command: str, response: str) -> None:
        for cb in self._response_callbacks:
            try:
                cb(command, response)
            except Exception:
                logger.exception("Response callback raised an exception")

    @property
    def status(self) -> ConnectionStatus:
        with self._status_lock:
            return self._status

    @property
    def is_connected(self) -> bool:
        return self.status == ConnectionStatus.CONNECTED

    # ---------------------------------------------------------
    # Connection lifecycle
    # ---------------------------------------------------------

    def connect(self, port: str, baud_rate: int = SERIAL_DEFAULTS.default_baud_rate) -> None:
        """Kick off a connection attempt on the worker thread (non-blocking)."""
        if self._worker_thread and self._worker_thread.is_alive():
            self.disconnect()

        self._port = port
        self._baud_rate = baud_rate
        self._stop_event.clear()
        self._reconnect_enabled = True

        self._worker_thread = threading.Thread(
            target=self._run, name="SerialWorker", daemon=True
        )
        self._worker_thread.start()

    def disconnect(self) -> None:
        """Stop the worker thread and close the port cleanly."""
        self._reconnect_enabled = False
        self._stop_event.set()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=SERIAL_DEFAULTS.timeout_seconds + 1)
        self._close_port()
        self._emit_status(ConnectionStatus.DISCONNECTED, "Disconnected by user")

    def reconnect(self) -> None:
        """Force a fresh reconnect attempt using the last-used port/baud."""
        if not self._port:
            logger.warning("Cannot reconnect: no port previously configured")
            return
        self.connect(self._port, self._baud_rate)

    def send(self, command: str) -> None:
        """Enqueue a command string for transmission by the worker thread."""
        if not self.is_connected:
            logger.warning("Dropping command '%s': not connected", command)
            return
        self._send_queue.put(command)

    # ---------------------------------------------------------
    # Worker thread body
    # ---------------------------------------------------------

    def _open_port(self) -> bool:
        try:
            self._serial = serial.Serial(
                port=self._port,
                baudrate=self._baud_rate,
                timeout=SERIAL_DEFAULTS.timeout_seconds,
                write_timeout=SERIAL_DEFAULTS.write_timeout_seconds,
            )
            return True
        except serial.SerialException as exc:
            logger.error("Failed to open port %s: %s", self._port, exc)
            return False

    def _close_port(self) -> None:
        if self._serial and self._serial.is_open:
            try:
                self._serial.close()
            except serial.SerialException:
                pass
        self._serial = None

    def _handshake(self) -> bool:
        """Send a PING and wait for the expected PONG to confirm firmware presence."""
        if not self._serial:
            return False
        try:
            line = SERIAL_DEFAULTS.handshake_command + SERIAL_DEFAULTS.line_terminator
            self._serial.write(line.encode("utf-8"))
            self._serial.flush()
            reply = self._serial.readline().decode("utf-8", errors="ignore").strip()
            return SERIAL_DEFAULTS.handshake_expected_reply in reply
        except serial.SerialException:
            return False

    def _run(self) -> None:
        attempts = 0
        while not self._stop_event.is_set():
            self._emit_status(ConnectionStatus.CONNECTING, f"Opening {self._port}")

            if not self._open_port():
                attempts += 1
                if attempts >= SERIAL_DEFAULTS.connect_retry_attempts:
                    self._emit_status(
                        ConnectionStatus.ERROR,
                        f"Failed to open {self._port} after {attempts} attempts",
                    )
                    return
                time.sleep(SERIAL_DEFAULTS.connect_retry_delay_seconds)
                continue

            # Firmware handshake is best-effort: absence doesn't block the
            # connection, since not all Dobot firmwares implement PING/PONG.
            self._handshake()

            attempts = 0
            self._emit_status(ConnectionStatus.CONNECTED, f"Connected to {self._port}")
            self._io_loop()

            if self._stop_event.is_set():
                return

            # Connection dropped unexpectedly — attempt to reconnect.
            self._close_port()
            if self._reconnect_enabled:
                self._emit_status(ConnectionStatus.RECONNECTING, "Connection lost, retrying…")
                time.sleep(SERIAL_DEFAULTS.reconnect_interval_seconds)
            else:
                return

    def _io_loop(self) -> None:
        """Main read/write loop while the port is open and healthy."""
        while not self._stop_event.is_set():
            if not self._serial or not self._serial.is_open:
                return

            try:
                command = self._send_queue.get(timeout=0.1)
            except queue.Empty:
                command = None

            if command is not None:
                try:
                    payload = command + SERIAL_DEFAULTS.line_terminator
                    self._serial.write(payload.encode("utf-8"))
                    self._serial.flush()
                    response = self._serial.readline().decode("utf-8", errors="ignore").strip()
                    if not response:
                        self._emit_status(ConnectionStatus.TIMEOUT, f"No reply to '{command}'")
                        self._emit_status(ConnectionStatus.CONNECTED, "Resumed after timeout")
                    self._emit_response(command, response)
                except serial.SerialException as exc:
                    logger.error("Serial I/O error: %s", exc)
                    return
