from pathlib import Path
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
BEST_PT = ROOT / "runs" / "detect" / "potatobot_v1-2" / "weights" / "best.pt"

model = YOLO(str(BEST_PT))
exported_path = model.export(format="ncnn", imgsz=416)
print("Exported NCNN model to:", exported_path)
