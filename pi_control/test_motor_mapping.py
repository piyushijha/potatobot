from pi_control.controller import ChassisController


def describe_wheel(value: int) -> str:
    if value > 0:
        return f"FORWARD (+{value})"
    if value < 0:
        return f"REVERSE ({value})"
    return "STOP (0)"


def run_mapping_tests():
    weed_left = type("MockWeed", (), {"center": (250, 383)})()
    weed_right = type("MockWeed", (), {"center": (390, 383)})()
    weed_center = type("MockWeed", (), {"center": (320, 383)})()

    cases = [
        ("Straight forward", {"crop_in_danger": False, "ready_to_zap": False, "target_weed": None}),
        ("Weed on left (x=250)", {"crop_in_danger": False, "ready_to_zap": True, "target_weed": weed_left}),
        ("Weed on right (x=390)", {"crop_in_danger": False, "ready_to_zap": True, "target_weed": weed_right}),
        ("Weed centered (x=320)", {"crop_in_danger": False, "ready_to_zap": True, "target_weed": weed_center}),
        ("Potato in zap zone", {"crop_in_danger": True, "ready_to_zap": True, "target_weed": weed_center}),
    ]

    for label, ev in cases:
        ctrl = ChassisController(invert_left=False, invert_right=False)
        cmd = ctrl.decide(ev)
        print(f"[{label}] -> {cmd.action}")
        print(f"   Left  (from rear looking to front caster): {describe_wheel(cmd.left_motor)}")
        print(f"   Right (from rear looking to front caster): {describe_wheel(cmd.right_motor)}")

    print("\n--- Testing invert_left=True (e.g., left Johnson motor wired reversed) ---")
    inv_ctrl = ChassisController(invert_left=True, invert_right=False)
    inv_cmd = inv_ctrl.decide(cases[1][1])
    print(f"Left={inv_cmd.left_motor} ({describe_wheel(inv_cmd.left_motor)}), Right={inv_cmd.right_motor} ({describe_wheel(inv_cmd.right_motor)})")


if __name__ == "__main__":
    run_mapping_tests()
