from pathlib import Path
from ultralytics import YOLO


class WeedClassifier:
    def __init__(self, model_path: str, imgsz: int = 224, weed_threshold: float = 0.6):
        self.model = YOLO(model_path, task="classify")
        self.imgsz = imgsz
        self.weed_threshold = weed_threshold

    def classify(self, source) -> dict:
        results = self.model.predict(source=source, imgsz=self.imgsz, verbose=False)
        probs = results[0].probs
        names = results[0].names

        scores = {names[i]: float(probs.data[i]) for i in range(len(names))}
        weed_conf = scores.get("weed", 0.0)
        crop_conf = scores.get("crop", 0.0)
        top_label = names[int(probs.top1)]
        top_conf = float(probs.top1conf)

        return {
            "top_label": top_label,
            "top_conf": top_conf,
            "weed_conf": weed_conf,
            "crop_conf": crop_conf,
            "is_weed": weed_conf >= self.weed_threshold,
        }


if __name__ == "__main__":
    model_dir = Path("runs/classify/train-2/weights/best_ncnn_model")
    sample = Path("C:/Users/piyus/Downloads/indianpotatoweeds_cls/val/weed/resized_DSC06846.JPG")
    clf = WeedClassifier(str(model_dir))
    print(clf.classify(str(sample)))
