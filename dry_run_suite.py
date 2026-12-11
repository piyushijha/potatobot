from datetime import datetime
from pathlib import Path
from typing import List

from gps_mapping.gps_logger import WeedGeoLogger
from pi_control.serial_bridge import Esp32SerialBridge
from pi_vision.detector import Detection, WeedPotatoDetector


def run_dry_run_suite(log_dir: str = "logs") -> Path:
    out_dir = Path(log_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = out_dir / f"dry_run_{timestamp}.log"

    scenarios: List[tuple[str, WeedPotatoDetector]] = [
        (
            "mock_in_zap_zone",
            WeedPotatoDetector(use_mock=True),
        ),
        (
            "weed_left_drive",
            WeedPotatoDetector(
                use_mock=False,
                infer_fn=lambda _f: [Detection(label="1", confidence=0.81, bbox=(110, 200, 170, 260))],
            ),
        ),
        (
            "weed_right_drive",
            WeedPotatoDetector(
                use_mock=False,
                infer_fn=lambda _f: [Detection(label="4", confidence=0.76, bbox=(470, 210, 535, 270))],
            ),
        ),
        (
            "multi_weed_zap_priority",
            WeedPotatoDetector(
                use_mock=False,
                infer_fn=lambda _f: [
                    Detection(label="2", confidence=0.91, bbox=(80, 140, 150, 210)),
                    Detection(label="5", confidence=0.79, bbox=(290, 350, 350, 410)),
                ],
            ),
        ),
        (
            "no_target_hold",
            WeedPotatoDetector(
                use_mock=False,
                infer_fn=lambda _f: [],
            ),
        ),
    ]

    lines: List[str] = [f"PotatoBot Dry-Run Log | {datetime.now().isoformat()}"]
    bridge = Esp32SerialBridge(port=None)
    logger = WeedGeoLogger()
    logged_zap = False

    try:
        for name, detector in scenarios:
            eval_res = detector.evaluate_frame(frame="SYNTHETIC_640x480_FRAME")
            cmd_out = bridge.send_eval(eval_res)
            summary = (
                f"[{name}] ready_to_zap={eval_res['ready_to_zap']} "
                f"weed_count={eval_res['weed_count']} -> {cmd_out}"
            )
            print(summary)
            lines.append(summary)

            if ",STOP_AND_ZAP," in cmd_out:
                target = eval_res.get("target_weed")
                conf = float(target.confidence) if target is not None else 0.90
                logger.log_zap(lat=17.445150, lon=78.348950, confidence=conf)
                logged_zap = True
                zap_note = f"[geo] Logged zap event (confidence={conf:.2f})"
                print(zap_note)
                lines.append(zap_note)

        if logged_zap:
            logger.build_map()
            map_note = "[geo] Rebuilt weed HTML map"
            print(map_note)
            lines.append(map_note)

        stop_out = bridge.stop()
        print(f"[cleanup] {stop_out}")
        lines.append(f"[cleanup] {stop_out}")
    finally:
        bridge.close()

    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return log_path


if __name__ == "__main__":
    saved_log = run_dry_run_suite()
    print(f"Saved dry-run log to: {saved_log}")
