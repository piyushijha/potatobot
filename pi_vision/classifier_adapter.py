from typing import Callable, List, Tuple
from pi_vision.classifier import WeedClassifier
from pi_vision.detector import Detection, FRAME_HEIGHT, FRAME_WIDTH, ZAP_ZONE


def _default_zap_bbox(zap_zone: Tuple[int, int, int, int] = ZAP_ZONE) -> Tuple[int, int, int, int]:
    zx1, zy1, zx2, zy2 = zap_zone
    pad_x = max(8, (zx2 - zx1) // 6)
    pad_y = max(8, (zy2 - zy1) // 6)
    return (zx1 + pad_x, zy1 + pad_y, zx2 - pad_x, zy2 - pad_y)


def make_classifier_infer_fn(
    classifier: WeedClassifier,
    zap_zone: Tuple[int, int, int, int] = ZAP_ZONE,
) -> Callable[[object], List[Detection]]:
    """
    Adapt frame-level WeedClassifier output into Detection objects for pipeline testing.
    Note: Classification does not provide true spatial bounding boxes or potato localization
    for ZAP_ZONE overlap checks; replace with a box detector for live steering/zapping.
    """
    bbox = _default_zap_bbox(zap_zone)

    def _infer(frame) -> List[Detection]:
        # Support passing either an image path/array or a (frame, path) tuple during testing
        source = frame[1] if isinstance(frame, tuple) and len(frame) == 2 else frame
        pred = classifier.classify(source)
        detections: List[Detection] = []

        if pred.get("is_weed", False):
            detections.append(
                Detection(
                    label="weed",
                    confidence=float(pred.get("weed_conf", 0.0)),
                    bbox=bbox,
                )
            )
        return detections

    return _infer
