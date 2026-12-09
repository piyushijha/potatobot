from pi_control.controller import ControlCommand

try:
    import serial  # type: ignore
except ImportError:
    serial = None


def format_command_line(cmd: ControlCommand) -> str:
    return (
        f"CMD,{cmd.action},{cmd.left_motor},{cmd.right_motor},"
        f"{cmd.servo_deploy_s:.2f},{cmd.zap_pulse_s:.2f},"
        f"{cmd.discharge_dwell_s:.2f},{cmd.servo_retract_s:.2f}\n"
    )


class Esp32SerialBridge:
    def __init__(self, port: str | None = None, baudrate: int = 115200, timeout: float = 0.5):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._conn = None

        if port and serial is not None:
            self._conn = serial.Serial(port=port, baudrate=baudrate, timeout=timeout)

    def send(self, cmd: ControlCommand) -> str:
        line = format_command_line(cmd)
        if self._conn is not None and self._conn.is_open:
            self._conn.write(line.encode("utf-8"))
            resp = self._conn.readline().decode("utf-8", errors="ignore").strip()
            return resp or "SENT_NO_ACK"
        return f"DRY_RUN -> {line.strip()}"

    def close(self):
        if self._conn is not None and self._conn.is_open:
            self._conn.close()


def main():
    bridge = Esp32SerialBridge(port=None)
    sample = ControlCommand(
        action="STOP_AND_ZAP",
        left_motor=0,
        right_motor=0,
        reason="Weed aligned",
        servo_deploy_s=0.30,
        zap_pulse_s=0.29,
        discharge_dwell_s=0.12,
        servo_retract_s=0.30,
    )
    print(bridge.send(sample))


if __name__ == "__main__":
    main()
