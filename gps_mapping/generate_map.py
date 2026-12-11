import csv
from pathlib import Path
import folium
from folium.plugins import Fullscreen, HeatMap, MeasureControl

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "zap_log.csv"
OUT_HTML = HERE / "weed_map.html"

FALLBACK_EVENTS = [
    {
        "timestamp": "10:14:05",
        "lat": 12.92372,
        "lon": 77.49871,
        "class_id": "2",
        "conf": 0.91,
        "action": "CMD,STOP_AND_ZAP",
    },
    {
        "timestamp": "10:14:18",
        "lat": 12.92375,
        "lon": 77.49874,
        "class_id": "3",
        "conf": 0.84,
        "action": "CMD,STOP_AND_ZAP",
    },
    {
        "timestamp": "10:14:32",
        "lat": 12.92379,
        "lon": 77.49878,
        "class_id": "2",
        "conf": 0.95,
        "action": "CMD,STOP_AND_ZAP",
    },
    {
        "timestamp": "10:14:49",
        "lat": 12.92383,
        "lon": 77.49881,
        "class_id": "0",
        "conf": 0.78,
        "action": "CMD,STOP_AND_ZAP",
    },
    {
        "timestamp": "10:15:04",
        "lat": 12.92386,
        "lon": 77.49885,
        "class_id": "2",
        "conf": 0.89,
        "action": "CMD,STOP_AND_ZAP",
    },
]


def load_zap_events(csv_file: Path) -> list[dict]:
    if not csv_file.exists():
        return FALLBACK_EVENTS

    events: list[dict] = []
    with csv_file.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float((row.get("lat") or "").strip())
                lon = float((row.get("lon") or "").strip())
                raw_conf = (
                    row.get("confidence")
                    if row.get("confidence") not in (None, "")
                    else row.get("conf", 0.5)
                )
                conf = float(raw_conf)
            except (ValueError, TypeError):
                continue

            # Skip invalid or uninitialized GPS fixes
            if lat == 0.0 and lon == 0.0:
                continue

            ts = (row.get("timestamp_utc") or row.get("timestamp") or "").strip()
            events.append(
                {
                    "timestamp": ts,
                    "lat": lat,
                    "lon": lon,
                    "class_id": (row.get("class_id") or "?").strip() or "?",
                    "conf": conf,
                    "action": (row.get("action") or "LOGGED").strip() or "LOGGED",
                }
            )

    return events if events else FALLBACK_EVENTS


def build_map(events: list[dict], out_html: Path) -> None:
    center_lat = sum(e["lat"] for e in events) / len(events)
    center_lon = sum(e["lon"] for e in events) / len(events)
    avg_conf = sum(e["conf"] for e in events) / len(events)

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=19,
        max_zoom=22,
        control_scale=True,
        tiles=None,
    )

    # Default base layer: Satellite View (avoids OSM 403 tile blocks)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite View",
        max_native_zoom=19,
        max_zoom=22,
        overlay=False,
        control=True,
        show=True,
    ).add_to(m)

    # Optional Street Map layer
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
    ).add_to(m)

    # Robot path
    path_coords = [[e["lat"], e["lon"]] for e in events]
    folium.PolyLine(
        locations=path_coords,
        color="#00d4ff",
        weight=3,
        opacity=0.9,
        tooltip="PotatoBot Traverse Path",
    ).add_to(m)

    # Zap markers
    zap_group = folium.FeatureGroup(name="Weed Zap Points", show=True)
    for idx, ev in enumerate(events, start=1):
        color = "#ff3b30" if ev["conf"] >= 0.85 else "#ff9500"
        popup_html = (
            f"<div style='font-family: sans-serif; min-width: 175px;'>"
            f"<h4 style='margin: 0 0 6px 0; color: #b91c1c;'>Zap #{idx}</h4>"
            f"<b>Class ID:</b> {ev['class_id']}<br>"
            f"<b>Confidence:</b> {ev['conf']:.2f}<br>"
            f"<b>Action:</b> {ev['action']}<br>"
            f"<b>Coords:</b> {ev['lat']:.6f}, {ev['lon']:.6f}<br>"
            f"<b>Time:</b> {ev['timestamp']}"
            f"</div>"
        )
        folium.CircleMarker(
            location=[ev["lat"], ev["lon"]],
            radius=7,
            color="#ffffff",
            weight=1.5,
            fill=True,
            fill_color=color,
            fill_opacity=0.92,
            tooltip=f"Zap #{idx} (ID {ev['class_id']}, conf {ev['conf']:.2f})",
            popup=folium.Popup(popup_html, max_width=260),
        ).add_to(zap_group)
    zap_group.add_to(m)

    # Toggleable weed density heatmap
    heat_data = [[e["lat"], e["lon"], e["conf"]] for e in events]
    HeatMap(
        heat_data,
        name="Weed Density Heatmap",
        radius=18,
        blur=14,
        max_zoom=21,
        show=False,
    ).add_to(m)

    # Field telemetry HUD card
    hud_html = f"""
    <div style="
        position: fixed; bottom: 24px; left: 24px; z-index: 9999;
        background: rgba(17, 24, 39, 0.92); color: #f9fafb;
        padding: 12px 16px; border-radius: 10px; font-family: sans-serif;
        box-shadow: 0 4px 12px rgba(0,0,0,0.35); font-size: 13px;
    ">
        <div style="font-weight: 700; font-size: 14px; margin-bottom: 4px;">PotatoBot Field Telemetry</div>
        <div>Logged Events: <b>{len(events)}</b></div>
        <div>Avg Confidence: <b>{avg_conf:.2f}</b></div>
        <div>Center: <b>{center_lat:.5f}, {center_lon:.5f}</b></div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(hud_html))

    folium.LayerControl(collapsed=False).add_to(m)
    Fullscreen().add_to(m)
    MeasureControl(primary_length_unit="meters").add_to(m)

    out_html.parent.mkdir(parents=True, exist_ok=True)
    m.save(str(out_html))
    print(f"Saved map with {len(events)} points to {out_html}")


if __name__ == "__main__":
    zap_events = load_zap_events(CSV_PATH)
    build_map(zap_events, OUT_HTML)