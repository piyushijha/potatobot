import csv
from datetime import datetime, timezone
from pathlib import Path
import folium

BASE_DIR = Path(__file__).resolve().parent

SATELLITE_TILES = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
)


class WeedGeoLogger:
    def __init__(
        self,
        csv_path: str | Path = BASE_DIR / "zap_log.csv",
        map_path: str | Path = BASE_DIR / "weed_map.html",
    ):
        self.csv_path = Path(csv_path)
        self.map_path = Path(map_path)
        self.map_path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[tuple[str, float, float, float, str, str]] = []

        if not self.csv_path.exists():
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(
                    ["timestamp_utc", "lat", "lon", "confidence", "class_id", "action"]
                )
        else:
            self._load_existing_events()

    def _load_existing_events(self) -> None:
        with open(self.csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    ts = (row.get("timestamp_utc") or row.get("timestamp") or "").strip()
                    lat = float((row.get("lat") or "").strip())
                    lon = float((row.get("lon") or "").strip())
                    raw_conf = (
                        row.get("confidence")
                        if row.get("confidence") not in (None, "")
                        else row.get("conf")
                    )
                    conf = float(raw_conf)
                    if lat == 0.0 and lon == 0.0:
                        continue
                    class_id = (row.get("class_id") or "?").strip() or "?"
                    action = (row.get("action") or "LOGGED").strip() or "LOGGED"
                    self.events.append((ts, lat, lon, conf, class_id, action))
                except (KeyError, ValueError, TypeError):
                    continue

    def log_zap(
        self,
        lat: float,
        lon: float,
        confidence: float,
        class_id: str | int = "",
        action: str = "CMD,STOP_AND_ZAP",
    ) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        cid_str = str(class_id).strip() if str(class_id).strip() != "" else "?"
        act_str = str(action).strip() if str(action).strip() != "" else "LOGGED"
        self.events.append((ts, lat, lon, confidence, cid_str, act_str))
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(
                [ts, f"{lat:.6f}", f"{lon:.6f}", f"{confidence:.2f}", cid_str, act_str]
            )

    def build_map(self) -> None:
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

        _, first_lat, first_lon, _, _, _ = self.events[0]
        fmap = folium.Map(
            location=[first_lat, first_lon],
            zoom_start=19,
            max_zoom=22,
            control_scale=True,
            tiles=None,
        )

        folium.TileLayer(
            tiles=SATELLITE_TILES,
            attr="Esri World Imagery",
            name="Satellite View",
            max_native_zoom=19,
            max_zoom=22,
            overlay=False,
            control=True,
            show=True,
        ).add_to(fmap)

        folium.TileLayer(
            tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            attr="© OpenStreetMap contributors",
            name="Street Map",
            max_native_zoom=19,
            max_zoom=22,
            overlay=False,
            control=True,
            show=False,
            referrer_policy="strict-origin",
        ).add_to(fmap)

        if len(self.events) > 1:
            folium.PolyLine(
                locations=[[lat, lon] for _, lat, lon, _, _, _ in self.events],
                color="#00d4ff",
                weight=3,
                opacity=0.85,
                tooltip="PotatoBot Traverse Path",
            ).add_to(fmap)

        for idx, (ts, lat, lon, conf, class_id, action) in enumerate(self.events, start=1):
            popup_text = (
                f"<b>Zap #{idx}</b><br>"
                f"Class ID: {class_id}<br>"
                f"Confidence: {conf:.2f}<br>"
                f"Action: {action}<br>"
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
                tooltip=f"Zap #{idx} (ID {class_id}, conf {conf:.2f})",
            ).add_to(fmap)

        folium.LayerControl(collapsed=False).add_to(fmap)

        if len(self.events) > 1:
            coords = [[lat, lon] for _, lat, lon, _, _, _ in self.events]
            fmap.fit_bounds(coords, padding=(25, 25))

        fmap.save(str(self.map_path))