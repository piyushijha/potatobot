from dataclasses import dataclass
import time

FRAME_AREA_PX = 640 * 480  # RPi Cam v1.3 mode at 640x480


@dataclass
class ControlCommand:
    action: str  # "STOP_AND_ZAP", "HOLD_SAFE", "DRIVE_FORWARD"
    left_motor: int  # -100 to 100
    right_motor: int  # -100 to 100
    reason: str
    servo_deploy_s: float = 0.0
    zap_pulse_s: float = 0.0
    discharge_dwell_s: float = 0.0
    servo_retract_s: float = 0.0


class ChassisController:
    def __init__(
        self,
        cruise_speed: int = 45,
        frame_center_x: int = 320,
        deadband_px: int = 25,
        invert_left: bool = False,
        invert_right: bool = False,
        min_pulse_s: float = 0.20,
        max_pulse_s: float = 0.65,
        servo_travel_s: float = 0.30,
        discharge_dwell_s: float = 0.12,
        cooldown_s: float = 1.2,
    ):
        self.cruise_speed = cruise_speed
        self.frame_center_x = frame_center_x
        self.deadband_px = deadband_px
        self.invert_left = invert_left
        self.invert_right = invert_right
        self.min_pulse_s = min_pulse_s
        self.max_pulse_s = max_pulse_s
        self.servo_travel_s = servo_travel_s
        self.discharge_dwell_s = discharge_dwell_s
        self.cooldown_s = cooldown_s
        self._last_zap_time: float = 0.0

    def _apply_polarity(self, left: int, right: int) -> tuple[int, int]:
        l_val = -left if self.invert_left else left
        r_val = -right if self.invert_right else right
        return (max(-100, min(100, l_val)), max(-100, min(100, r_val)))

    def compute_zap_pulse_from_bbox(
        self, bbox: tuple[int, int, int, int] | None, battery_low: bool = False
    ) -> tuple[float, float]:
        if bbox is None:
            area_pct = 1.5
        else:
            x1, y1, x2, y2 = bbox
            box_area = max(1, (x2 - x1) * (y2 - y1))
            area_pct = (box_area / FRAME_AREA_PX) * 100.0

        # Scale linearly from 0.5% frame area (tiny seedling) to 6.0% (large rosette)
        norm = max(0.0, min(1.0, (area_pct - 0.5) / 5.5))
        pulse = self.min_pulse_s + norm * (self.max_pulse_s - self.min_pulse_s)
        if battery_low:
            pulse *= 0.80
        return round(pulse, 3), round(area_pct, 2)

    def decide(self, evaluation: dict, now: float | None = None, battery_low: bool = False) -> ControlCommand:
        current_time = time.monotonic() if now is None else now

        if evaluation.get("crop_in_danger"):
            l_cmd, r_cmd = self._apply_polarity(0, 0)
            return ControlCommand(
                action="HOLD_SAFE",
                left_motor=l_cmd,
                right_motor=r_cmd,
                reason="Potato overlaps Zap Zone",
            )

        if evaluation.get("ready_to_zap") and evaluation.get("target_weed"):
            target = evaluation["target_weed"]
            cx, _ = target.center
            if abs(cx - self.frame_center_x) <= self.deadband_px:
                l_cmd, r_cmd = self._apply_polarity(0, 0)
                elapsed = current_time - self._last_zap_time
                if self._last_zap_time > 0 and elapsed < self.cooldown_s:
                    return ControlCommand(
                        action="HOLD_SAFE",
                        left_motor=l_cmd,
                        right_motor=r_cmd,
                        reason=f"ZVS cooldown active ({elapsed:.2f}s / {self.cooldown_s:.2f}s)",
                    )

                bbox = getattr(target, "bbox", None)
                pulse_s, area_pct = self.compute_zap_pulse_from_bbox(bbox=bbox, battery_low=battery_low)
                self._last_zap_time = current_time
                return ControlCommand(
                    action="STOP_AND_ZAP",
                    left_motor=l_cmd,
                    right_motor=r_cmd,
                    reason=f"Weed aligned at x={cx}, canopy={area_pct}% frame",
                    servo_deploy_s=self.servo_travel_s,
                    zap_pulse_s=pulse_s,
                    discharge_dwell_s=self.discharge_dwell_s,
                    servo_retract_s=self.servo_travel_s,
                )

            steer = 15 if cx > self.frame_center_x else -15
            l_cmd, r_cmd = self._apply_polarity(self.cruise_speed + steer, self.cruise_speed - steer)
            return ControlCommand(
                action="DRIVE_FORWARD",
                left_motor=l_cmd,
                right_motor=r_cmd,
                reason=f"Aligning toward weed at x={cx}",
            )

        l_cmd, r_cmd = self._apply_polarity(self.cruise_speed, self.cruise_speed)
        return ControlCommand(
            action="DRIVE_FORWARD",
            left_motor=l_cmd,
            right_motor=r_cmd,
            reason="No zappable weed in zone; advancing",
        )


def main():
    ctrl = ChassisController()
    samples = [
        ("Tiny seedling", (305, 365, 335, 395)),      # ~900 px (~0.29%)
        ("Medium weed", (288, 345, 352, 422)),        # ~4,928 px (~1.60%)
        ("Large rosette", (255, 320, 385, 440)),      # ~15,600 px (~5.08%)
    ]
    for idx, (label, bbox) in enumerate(samples):
        ev = {
            "crop_in_danger": False,
            "ready_to_zap": True,
            "target_weed": type("MockWeed", (), {"center": (320, 383), "bbox": bbox})(),
        }
        cmd = ctrl.decide(ev, now=10.0 + idx * 3.0)
        print(f"{label} -> pulse={cmd.zap_pulse_s}s, deploy={cmd.servo_deploy_s}s, dwell={cmd.discharge_dwell_s}s | {cmd.reason}")


if __name__ == "__main__":
    main()
