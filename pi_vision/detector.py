from dataclasses import dataclass
from typing import List, Tuple

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
ZAP_ZONE: Tuple[int, int, int, int] = (260, 320, 380, 440)  # (x1, y1, x2, y2)


@dataclass
class Detection:
    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]

    @property
    def center(self) -> Tuple[int, int]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)


def boxes_overlap(box_a: Tuple[int, int, int, int], box_b: Tuple[int, int, int, int]) -> bool:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    return not (ax2 < bx1 or ax1 > bx2 or ay2 < by1 or ay1 > by2)


def is_in_zap_zone(det: Detection, zap_zone: Tuple[int, int, int, int] = ZAP_ZONE) -> bool:
    cx, cy = det.center
    zx1, zy1, zx2, zy2 = zap_zone
    return zx1 <= cx <= zx2 and zy1 <= cy <= zy2


class WeedPotatoDetector:
    def __init__(self, conf_threshold: float = 0.5, use_mock: bool = True):
        self.conf_threshold = conf_threshold
        self.use_mock = use_mock

    def detect(self, frame=None) -> List[Detection]:
        if self.use_mock:
            return [
                Detection(label="potato", confidence=0.93, bbox=(50, 190, 155, 310)),
                Detection(label="weed", confidence=0.88, bbox=(288, 345, 352, 422)),
            ]
        return []

    def evaluate_frame(self, frame=None) -> dict:
        detections = self.detect(frame)
        potatoes = [d for d in detections if d.label == "potato" and d.confidence >= self.conf_threshold]
        weeds = [d for d in detections if d.label == "weed" and d.confidence >= self.conf_threshold]

        crop_in_danger = any(boxes_overlap(p.bbox, ZAP_ZONE) for p in potatoes)
        zappable_weeds = [w for w in weeds if is_in_zap_zone(w)]

        return {
            "potato_count": len(potatoes),
            "weed_count": len(weeds),
            "crop_in_danger": crop_in_danger,
            "ready_to_zap": (not crop_in_danger) and (len(zappable_weeds) > 0),
            "target_weed": zappable_weeds[0] if zappable_weeds else (weeds[0] if weeds else None),
        }


def main():
    detector = WeedPotatoDetector(use_mock=True)
    result = detector.evaluate_frame()
    print("Potato count:", result["potato_count"])
    print("Weed count:", result["weed_count"])
    print("Crop in danger (Zap Zone overlap):", result["crop_in_danger"])
    print("Ready to zap:", result["ready_to_zap"])
    if result["target_weed"]:
        tw = result["target_weed"]
        print(f"Target weed: conf={tw.confidence:.2f}, center={tw.center}, bbox={tw.bbox}")


if __name__ == "__main__":
    main()
