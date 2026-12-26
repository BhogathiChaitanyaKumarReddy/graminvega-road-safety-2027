"""Optional physical LED / buzzer beacon bridge (USB Serial / GPIO) for field & pitch demos."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class HardwareBeaconBridge:
    """Sends SAFE / CAUTION / CRITICAL commands to an optional USB-serial microcontroller."""

    def __init__(self, port: Optional[str] = None, baudrate: int = 9600):
        self.port = port
        self.baudrate = baudrate
        self.last_cmd: str = "IDLE"
        self._serial = None
        if port:
            try:
                import serial  # type: ignore
                self._serial = serial.Serial(port, baudrate, timeout=0.2)
            except Exception as exc:
                logger.warning("Hardware beacon serial unavailable (%s); running in log-only mode.", exc)

    def send_state(self, risk_level: str) -> str:
        cmd = {
            "CRITICAL": "FLASH_RED_12HZ",
            "CAUTION": "PULSE_AMBER",
            "SAFE": "IDLE",
        }.get(risk_level, "IDLE")

        if cmd != self.last_cmd:
            self.last_cmd = cmd
            if self._serial is not None:
                try:
                    self._serial.write(f"{cmd}\n".encode("ascii"))
                except Exception as exc:
                    logger.warning("Serial write failed: %s", exc)
        return cmd
