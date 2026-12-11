import csv
from datetime import datetime, timezone
from pathlib import Path
import folium


class WeedGeoLogger:
    def __init__(
        self,
        csv_path: str = "gps_mapping/zap_log.csv",
        map_path: str = "gps_mapping/weed_map.html",
    ):
        self.csv_path = Path(csv_path)
        self.map_path = Path(map_path)
        self.map_path.parent.mkdir(parents=True, exist_ok=True)
        self.events = []

        if not self.csv_path.exists():
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["timestamp_utc", "lat", "lon", "confidence"])
        else:
            self._load_existing_events()

    def _load_existing_events(self):
        with open(self.csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    ts = row["timestamp_utc"]
                    lat = float(row["lat"])
                    lon = float(row["lon"])
                    conf = float(row["confidence"])
                    self.events.append((ts, lat, lon, conf))
                except (KeyError, ValueError, TypeError):
                    continue

    def log_zap(self, lat: float, lon: float, confidence: float):
        ts = datetime.now(timezone.utc).isoformat()
        self.events.append((ts, lat, lon, confidence))
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([ts, f"{lat:.6f}", f"{lon:.6f}", f"{confidence:.2f}"])

    def build_map(self):
        if not self.events:
            html = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Potato-Weed-Bot Zap Map</title></head>
<body>
  <h2>Logged Zap Events</h2>
  <p>No zap events recorded yet.</p>
</body>
</html>
"""
            self.map_path.write_text(html, encoding="utf-8")
            return

        _, first_lat, first_lon, _ = self.events[0]
        fmap = folium.Map(location=[first_lat, first_lon], zoom_start=19, max_zoom=22)

        for idx, (ts, lat, lon, conf) in enumerate(self.events, start=1):
            popup_text = (
                f"<b>Zap #{idx}</b><br>"
                f"Confidence: {conf:.2f}<br>"
                f"Lat: {lat:.6f}, Lon: {lon:.6f}<br>"
                f"Time (UTC): {ts}"
            )
            folium.CircleMarker(
                location=[lat, lon],
                radius=7,
                color="#c62828",
                weight=2,
                fill=True,
                fill_color="#ef5350",
                fill_opacity=0.85,
                popup=folium.Popup(popup_text, max_width=260),
                tooltip=f"Zap #{idx} (conf {conf:.2f})",
            ).add_to(fmap)

        # Fit map bounds if there are multiple distinct points
        if len(self.events) > 1:
            coords = [[lat, lon] for _, lat, lon, _ in self.events]
            fmap.fit_bounds(coords, padding=(25, 25))

        fmap.save(str(self.map_path))


def main():
    logger = WeedGeoLogger()
    logger.log_zap(lat=17.445100, lon=78.348900, confidence=0.88)
    logger.log_zap(lat=17.445120, lon=78.348930, confidence=0.91)
    logger.build_map()
    print("Wrote:", logger.csv_path, "and", logger.map_path)


if __name__ == "__main__":
    main()