from pathlib import Path
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
DATA_YAML = ROOT / "dataset" / "data.yaml"

model = YOLO("yolov8n.pt")

results = model.train(
    data=str(DATA_YAML),
    epochs=10,
    imgsz=416,
    batch=16,
    project=str(ROOT / "runs" / "detect"),
    name="potatobot_v1",
)
