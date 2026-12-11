from typing import Any, Dict, Tuple
from pi_control.controller import ControlCommand
from pi_vision.detector import FRAME_WIDTH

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


def eval_result_to_control_command(
    eval_result: Dict[str, Any],
    frame_width: int = FRAME_WIDTH,
    base_speed: int = 35,
    turn_gain: float = 25.0,
    center_tolerance_px: int = 40,
) -> ControlCommand:
    target = eval_result.get("target_weed")
    ready_to_zap = bool(eval_result.get("ready_to_zap", False))

    if target is None:
        return ControlCommand(
            action="HOLD",
            left_motor=0,
            right_motor=0,
            reason="No weed target",
            servo_deploy_s=0.0,
            zap_pulse_s=0.0,
            discharge_dwell_s=0.0,
            servo_retract_s=0.0,
        )

    cx, _ = target.center
    dx_px = int(cx) - (frame_width // 2)
    norm_offset = max(-1.0, min(1.0, dx_px / max(frame_width / 2.0, 1.0)))

    if ready_to_zap and abs(dx_px) <= center_tolerance_px:
        return ControlCommand(
            action="STOP_AND_ZAP",
            left_motor=0,
            right_motor=0,
            reason="Weed aligned in zap zone",
            servo_deploy_s=0.30,
            zap_pulse_s=0.29,
            discharge_dwell_s=0.12,
            servo_retract_s=0.30,
        )

    steer = int(round(norm_offset * turn_gain))
    left_motor = max(-100, min(100, base_speed + steer))
    right_motor = max(-100, min(100, base_speed - steer))
    return ControlCommand(
        action="DRIVE",
        left_motor=left_motor,
        right_motor=right_motor,
        reason=f"Aligning weed (dx={dx_px}px)",
        servo_deploy_s=0.0,
        zap_pulse_s=0.0,
        discharge_dwell_s=0.0,
        servo_retract_s=0.0,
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

    def send_eval(self, eval_result: Dict[str, Any]) -> str:
        return self.send(eval_result_to_control_command(eval_result))

    def stop(self) -> str:
        stop_cmd = ControlCommand(
            action="STOP",
            left_motor=0,
            right_motor=0,
            reason="Manual/clean stop",
            servo_deploy_s=0.0,
            zap_pulse_s=0.0,
            discharge_dwell_s=0.0,
            servo_retract_s=0.0,
        )
        return self.send(stop_cmd)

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