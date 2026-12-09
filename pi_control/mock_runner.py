from gps_mapping.gps_logger import WeedGeoLogger
from pi_control.controller import ChassisController
from pi_control.serial_bridge import Esp32SerialBridge
from pi_vision.detector import Detection, WeedPotatoDetector


def run_mock_pipeline():
    detector = WeedPotatoDetector(use_mock=True)
    controller = ChassisController(invert_left=False, invert_right=False)
    bridge = Esp32SerialBridge(port=None)
    logger = WeedGeoLogger()

    try:
        # Step 1: Default mock frame from detector
        eval_1 = detector.evaluate_frame()
        cmd_1 = controller.decide(eval_1, now=10.0)
        print("Frame 1 ->", cmd_1)
        print("   Serial:", bridge.send(cmd_1))

        # Step 2: Simulated aligned weed ready to zap (logs GPS point + sends zap timing)
        eval_2 = {
            "potato_count": 1,
            "weed_count": 1,
            "crop_in_danger": False,
            "ready_to_zap": True,
            "target_weed": Detection(label="weed", confidence=0.91, bbox=(295, 355, 345, 410)),
        }
        cmd_2 = controller.decide(eval_2, now=12.0)
        print("Frame 2 ->", cmd_2)
        print("   Serial:", bridge.send(cmd_2))

        if cmd_2.action == "STOP_AND_ZAP":
            logger.log_zap(lat=17.445150, lon=78.348950, confidence=0.91)
            logger.build_map()
            print("   Logged zap event to CSV and updated HTML map.")
    finally:
        bridge.close()


if __name__ == "__main__":
    run_mock_pipeline()
