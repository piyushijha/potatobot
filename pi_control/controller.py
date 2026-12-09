from dataclasses import dataclass


@dataclass
class ControlCommand:
    action: str  # "STOP_AND_ZAP", "HOLD_SAFE", "DRIVE_FORWARD"
    left_motor: int  # -100 to 100
    right_motor: int  # -100 to 100
    reason: str


class ChassisController:
    def __init__(
        self,
        cruise_speed: int = 45,
        frame_center_x: int = 320,
        deadband_px: int = 25,
        invert_left: bool = False,
        invert_right: bool = False,
    ):
        self.cruise_speed = cruise_speed
        self.frame_center_x = frame_center_x
        self.deadband_px = deadband_px
        self.invert_left = invert_left
        self.invert_right = invert_right

    def _apply_polarity(self, left: int, right: int) -> tuple[int, int]:
        l_val = -left if self.invert_left else left
        r_val = -right if self.invert_right else right
        return (max(-100, min(100, l_val)), max(-100, min(100, r_val)))

    def decide(self, evaluation: dict) -> ControlCommand:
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
                return ControlCommand(
                    action="STOP_AND_ZAP",
                    left_motor=l_cmd,
                    right_motor=r_cmd,
                    reason=f"Weed aligned at x={cx}",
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
    sample_eval = {
        "potato_count": 1,
        "weed_count": 1,
        "crop_in_danger": False,
        "ready_to_zap": True,
        "target_weed": type("MockWeed", (), {"center": (320, 383)})(),
    }
    ctrl = ChassisController()
    print(ctrl.decide(sample_eval))


if __name__ == "__main__":
    main()
