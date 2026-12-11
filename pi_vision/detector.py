from dataclasses import dataclass
from typing import Callable, List, Optional, Set, Tuple

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
ZAP_ZONE: Tuple[int, int, int, int] = (260, 320, 380, 440)  # (x1, y1, x2, y2)

DEFAULT_CONF_THRESHOLD = 0.40
WEED_CLASS_IDS: Set[int] = {0, 1, 2, 3, 4, 5}
POTATO_CLASS_IDS: Set[int] = set()


def _is_weed_label(label: str) -> bool:
    clean = label.strip().lower()
    if clean in {"potato", "crop"}:
        return False
    if clean in {"weed", "weeds"}:
        return True
    try:
        return int(clean) in WEED_CLASS_IDS
    except ValueError:
        return len(WEED_CLASS_IDS) > 0


def _is_potato_label(label: str) -> bool:
    clean = label.strip().lower()
    if clean in {"potato", "crop"}:
        return True
    try:
        return int(clean) in POTATO_CLASS_IDS
    except ValueError:
        return False


@dataclass
class Detection:
    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]

    @property
    def center(self) -> Tuple[int, int]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)

    @property
    def center_x_norm(self) -> float:
        cx, _ = self.center
        return max(-1.0, min(1.0, ((cx / max(float(FRAME_WIDTH), 1.0)) - 0.5) * 2.0))


def boxes_overlap(box_a: Tuple[int, int, int, int], box_b: Tuple[int, int, int, int]) -> bool:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    return not (ax2 < bx1 or ax1 > bx2 or ay2 < by1 or ay1 > by2)


def is_in_zap_zone(det: Detection, zap_zone: Tuple[int, int, int, int] = ZAP_ZONE) -> bool:
    cx, cy = det.center
    zx1, zy1, zx2, zy2 = zap_zone
    return zx1 <= cx <= zx2 and zy1 <= cy <= zy2


class WeedPotatoDetector:
    def __init__(
        self,
        conf_threshold: float = DEFAULT_CONF_THRESHOLD,
        weed_class_ids: Optional[Set[int]] = None,
        potato_class_ids: Optional[Set[int]] = None,
        use_mock: bool = True,
        infer_fn: Optional[Callable[[object], List[Detection]]] = None,
    ):
        self.conf_threshold = conf_threshold
        self.weed_class_ids = set(weed_class_ids) if weed_class_ids is not None else set(WEED_CLASS_IDS)
        self.potato_class_ids = set(potato_class_ids) if potato_class_ids is not None else set(POTATO_CLASS_IDS)
        self.use_mock = use_mock
        self.infer_fn = infer_fn

    def detect(self, frame=None) -> List[Detection]:
        if self.use_mock:
            return [
                Detection(label="1", confidence=0.88, bbox=(288, 345, 352, 422)),
            ]

        if frame is not None and self.infer_fn is not None:
            raw = self.infer_fn(frame)
            parsed: List[Detection] = []
            for item in raw:
                if isinstance(item, Detection):
                    parsed.append(item)
                elif isinstance(item, tuple) and len(item) == 3:
                    label, conf, bbox = item
                    parsed.append(Detection(label=str(label), confidence=float(conf), bbox=tuple(bbox)))
            return parsed

        return []

    def evaluate_frame(self, frame=None) -> dict:
        detections = self.detect(frame)
        potatoes = [
            d for d in detections
            if _is_potato_label(d.label) and d.confidence >= self.conf_threshold
        ]
        weeds = [
            d for d in detections
            if _is_weed_label(d.label) and d.confidence >= self.conf_threshold
        ]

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
    # 1. Default mock check (conf=0.40, classes 0-5 treated as weeds, POTATO_CLASS_IDS=set())
    mock_det = WeedPotatoDetector(use_mock=True)
    res_mock = mock_det.evaluate_frame()
    print(
        "Mock -> potato:",
        res_mock["potato_count"],
        "weed:",
        res_mock["weed_count"],
        "ready:",
        res_mock["ready_to_zap"],
    )

    # 2. Custom inference hook check (no external model required for smoke test)
    def dummy_infer(_frame):
        return [Detection(label="3", confidence=0.72, bbox=(295, 355, 345, 410))]

    hook_det = WeedPotatoDetector(use_mock=False, infer_fn=dummy_infer)
    res_hook = hook_det.evaluate_frame(frame="FAKE_640x480_FRAME")
    tw = res_hook["target_weed"]
    print(
        f"Hook -> ready={res_hook['ready_to_zap']}, "
        f"center={tw.center if tw else None}, bbox={tw.bbox if tw else None}"
    )


if __name__ == "__main__":
    main()