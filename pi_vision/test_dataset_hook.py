from pathlib import Path
from pi_control.controller import ChassisController
from pi_control.serial_bridge import Esp32SerialBridge
from pi_vision.detector import Detection, WeedPotatoDetector


def sample_dataset_infer(_image_path: Path):
    # Replace this stub with your trained model / OpenCV inference on the loaded image
    return [
        Detection(label="potato", confidence=0.91, bbox=(60, 140, 170, 260)),
        Detection(label="weed", confidence=0.86, bbox=(290, 350, 345, 415)),
    ]


def run_dataset_check(image_path: str | None = None):
    detector = WeedPotatoDetector(conf_threshold=0.5, use_mock=False, infer_fn=sample_dataset_infer)
    controller = ChassisController()
    bridge = Esp32SerialBridge(port=None)

    try:
        frame_ref = Path(image_path) if image_path else Path("sample_indian_potato_weed.jpg")
        evaluation = detector.evaluate_frame(frame=frame_ref)
        cmd = controller.decide(evaluation, now=20.0)
        serial_out = bridge.send(cmd)

        print("Image ref:", frame_ref)
        print("Evaluation:", {k: v for k, v in evaluation.items() if k != "target_weed"})
        print("Command:", cmd)
        print("Serial:", serial_out)
    finally:
        bridge.close()


if __name__ == "__main__":
    run_dataset_check()
