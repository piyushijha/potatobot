from dataclasses import dataclass


@dataclass
class ControlCommand:
    action: str  # "STOP_AND_ZAP", "HOLD_SAFE", "DRIVE_FORWARD"
    left_motor: int  # -100 to 100
    right_motor: int  # -100 to 100
    reason: str


class ChassisController:
    def __init__(self, cruise_speed: int = 45, frame_center_x: int = 320, deadband_px: int = 25):
        self.cruise_speed = cruise_speed
        self.frame_center_x = frame_center_x
        self.deadband_px = deadband_px

    def decide(self, evaluation: dict) -> ControlCommand:
        if evaluation.get("crop_in_danger"):
            return ControlCommand(
                action="HOLD_SAFE",
                left_motor=0,
                right_motor=0,
                reason="Potato overlaps Zap Zone",
            )

        if evaluation.get("ready_to_zap") and evaluation.get("target_weed"):
            target = evaluation["target_weed"]
            cx, _ = target.center
            if abs(cx - self.frame_center_x) <= self.deadband_px:
                return ControlCommand(
                    action="STOP_AND_ZAP",
                    left_motor=0,
                    right_motor=0,
                    reason=f"Weed aligned at x={cx}",
                )
            steer = 15 if cx > self.frame_center_x else -15
            return ControlCommand(
                action="DRIVE_FORWARD",
                left_motor=max(-100, min(100, self.cruise_speed + steer)),
                right_motor=max(-100, min(100, self.cruise_speed - steer)),
                reason=f"Aligning toward weed at x={cx}",
            )

        return ControlCommand(
            action="DRIVE_FORWARD",
            left_motor=self.cruise_speed,
            right_motor=self.cruise_speed,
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
    cmd = ctrl.decide(sample_eval)
    print(cmd)


if __name__ == "__main__":
    main()
