import csv
from datetime import datetime, timezone
from pathlib import Path


class WeedGeoLogger:
    def __init__(self, csv_path: str = "gps_mapping/zap_log.csv", map_path: str = "gps_mapping/weed_map.html"):
        self.csv_path = Path(csv_path)
        self.map_path = Path(map_path)
        self.events = []

        if not self.csv_path.exists():
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["timestamp_utc", "lat", "lon", "confidence"])

    def log_zap(self, lat: float, lon: float, confidence: float):
        ts = datetime.now(timezone.utc).isoformat()
        self.events.append((ts, lat, lon, confidence))
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([ts, f"{lat:.6f}", f"{lon:.6f}", f"{confidence:.2f}"])

    def build_map(self):
        rows_html = "\n".join(
            f"<li>{ts} — lat: {lat:.6f}, lon: {lon:.6f}, conf: {conf:.2f}</li>"
            for ts, lat, lon, conf in self.events
        )
        html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Potato-Weed-Bot Zap Log</title></head>
<body>
  <h2>Logged Zap Events</h2>
  <ul>
    {rows_html}
  </ul>
</body>
</html>
"""
        self.map_path.write_text(html, encoding="utf-8")


def main():
    logger = WeedGeoLogger()
    logger.log_zap(lat=17.445100, lon=78.348900, confidence=0.88)
    logger.log_zap(lat=17.445120, lon=78.348930, confidence=0.91)
    logger.build_map()
    print("Wrote:", logger.csv_path, "and", logger.map_path)


if __name__ == "__main__":
    main()
