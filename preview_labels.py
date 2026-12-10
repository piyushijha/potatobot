from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parent
IMG_DIR = ROOT / "dataset" / "train" / "images"
LBL_DIR = ROOT / "dataset" / "train" / "labels"
OUT_PATH = ROOT / "preview_boxed.jpg"

# Distinct BGR colors for class IDs 0..5
COLORS = {
    0: (0, 220, 0),     # Green
    1: (0, 0, 255),     # Red
    2: (255, 160, 0),   # Blue/Cyan
    3: (0, 215, 255),   # Yellow/Gold
    4: (255, 0, 255),   # Magenta
    5: (255, 255, 0),   # Cyan
}

# Pick the first image that has a non-empty label file
chosen_img = None
chosen_lbl = None
for img_path in sorted(IMG_DIR.glob("*.jpg")):
    stem_prefix = img_path.name.split(".rf.")[0]
    matches = list(LBL_DIR.glob(f"{stem_prefix}*.txt"))
    if matches and matches[0].stat().st_size > 0:
        chosen_img = img_path
        chosen_lbl = matches[0]
        break

img = cv2.imread(str(chosen_img))
h, w = img.shape[:2]

for line in chosen_lbl.read_text(encoding="utf-8").splitlines():
    parts = line.strip().split()
    if len(parts) < 5:
        continue
    cls_id = int(parts[0])
    xc, yc, bw, bh = map(float, parts[1:5])

    x1 = max(0, int((xc - bw / 2.0) * w))
    y1 = max(0, int((yc - bh / 2.0) * h))
    x2 = min(w - 1, int((xc + bw / 2.0) * w))
    y2 = min(h - 1, int((yc + bh / 2.0) * h))

    color = COLORS.get(cls_id, (200, 200, 200))
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
    cv2.putText(
        img,
        f"id:{cls_id}",
        (x1, max(16, y1 - 5)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        2,
    )

cv2.imwrite(str(OUT_PATH), img)
print(f"Saved {OUT_PATH.name} from {chosen_img.name} using {chosen_lbl.name}")
