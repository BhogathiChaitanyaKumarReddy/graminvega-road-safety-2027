"""Generate authentic, non-AI engineering figures from real footage & IRC:73 equations."""

from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from src.physics import RoadConditions, assess_vehicle_risk, stopping_sight_distance_m
from src.tracker import MonocularSpeedTracker

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = Path(__file__).resolve().parent / "figures"


def make_real_detection_figure() -> Path:
    """Run actual YOLOv8n + Kalman tracker on real_highway.mp4 and save an annotated frame."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / "real_yolov8_detection.png"
    cap = cv2.VideoCapture(str(ROOT / "api" / "real_highway.mp4"))
    tracker = MonocularSpeedTracker(
        frame_width=960,
        frame_height=540,
        fps=25.0,
        src_norm=[[0.34, 0.35], [0.66, 0.35], [0.94, 0.94], [0.06, 0.94]],
        road_width_m=14.0,
        road_length_m=90.0,
    )
    cond = RoadConditions(available_sight_m=65.0, friction=0.35, grade=-0.02, reaction_time_s=2.5)

    best_frame = None
    best_count = -1
    for i in range(75):
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.resize(frame, (960, 540))
        tracks = tracker.step(frame)
        if i >= 12 and len(tracks) >= best_count:
            vis = frame.copy()
            pts = np.array([[int(0.34*960), int(0.35*540)], [int(0.66*960), int(0.35*540)], [int(0.94*960), int(0.94*540)], [int(0.06*960), int(0.94*540)]], dtype=np.int32)
            cv2.polylines(vis, [pts], True, (248, 189, 56), 2, cv2.LINE_AA)
            for trk in tracks:
                x, y, bw, bh = trk.bbox
                risk = assess_vehicle_risk(trk.speed_kmh, max(0.0, trk.pos_m[1]), cond, trk.speed_std_kmh, trk.vehicle_class)
                col = (40, 40, 235) if risk.risk_level == "CRITICAL" else ((0, 175, 245) if risk.risk_level == "CAUTION" else (50, 195, 85))
                cv2.rectangle(vis, (x, y), (x + bw, y + bh), col, 2)
                name = {"two_wheeler": "Bike", "heavy_vehicle": "Truck"}.get(trk.vehicle_class, "Car")
                lbl = f"{name} {trk.track_id} | {risk.speed_kmh:.0f} km/h | SSD95:{risk.stopping_distance_95_m:.0f}m"
                cv2.rectangle(vis, (x, max(0, y - 22)), (min(960, x + 265), y), col, -1)
                cv2.putText(vis, lbl, (x + 5, max(15, y - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 255, 255), 1, cv2.LINE_AA)
            best_frame = vis
            best_count = len(tracks)
    cap.release()
    if best_frame is not None:
        cv2.imwrite(str(out), best_frame)
    return out


def make_irc73_ssd_plot() -> Path:
    """Render a clean, crisp IRC:73 Stopping Sight Distance vs Speed engineering chart."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / "irc73_ssd_curve.png"
    W, H = 1080, 620
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    try:
        f_title = ImageFont.truetype("arialbd.ttf", 26)
        f_axis = ImageFont.truetype("arial.ttf", 18)
        f_lbl = ImageFont.truetype("arialbd.ttf", 18)
    except Exception:
        f_title = f_axis = f_lbl = ImageFont.load_default()

    draw.text((70, 24), "IRC:73 Stopping Sight Distance (SSD) vs. Vehicle Speed", fill=(15, 23, 42), font=f_title)
    x0, y0, x1, y1 = 100, 90, 1020, 540
    draw.rectangle([x0, y0, x1, y1], outline=(100, 116, 139), width=2)

    max_ssd = 240.0
    to_x = lambda spd: int(x0 + ((spd - 20.0) / 100.0) * (x1 - x0))
    to_y = lambda ssd: int(y1 - (min(max_ssd, ssd) / max_ssd) * (y1 - y0))

    # Gridlines
    for s in [0, 60, 120, 180, 240]:
        yy = to_y(s)
        draw.line([(x0, yy), (x1, yy)], fill=(226, 232, 240), width=1)
        draw.text((38, yy - 10), f"{s}m", fill=(71, 85, 105), font=f_axis)
    for spd in range(20, 121, 20):
        xx = to_x(spd)
        draw.line([(xx, y0), (xx, y1)], fill=(226, 232, 240), width=1)
        draw.text((xx - 18, y1 + 12), f"{spd}", fill=(71, 85, 105), font=f_axis)
    draw.text((480, H - 35), "Vehicle Speed (km/h)", fill=(15, 23, 42), font=f_lbl)

    # 65m Blind Curve Sight Line
    y_sight = to_y(65.0)
    draw.line([(x0, y_sight), (x1, y_sight)], fill=(217, 119, 6), width=3)
    draw.text((x0 + 18, y_sight - 24), "NH-55 Blind Curve Available Sight Distance (65m)", fill=(180, 83, 9), font=f_lbl)

    speeds = list(range(20, 121, 5))
    dry_pts = [(to_x(s), to_y(stopping_sight_distance_m(s, friction=0.35, grade=-0.02, reaction_time_s=2.5))) for s in speeds]
    wet_pts = [(to_x(s), to_y(stopping_sight_distance_m(s, friction=0.25, grade=-0.02, reaction_time_s=2.8))) for s in speeds]

    draw.line(dry_pts, fill=(3, 105, 161), width=4)
    draw.line(wet_pts, fill=(220, 38, 38), width=4)

    # Legend box
    draw.rectangle([x0 + 25, y0 + 20, x0 + 430, y0 + 105], fill=(248, 250, 252), outline=(203, 213, 225), width=2)
    draw.line([(x0 + 40, y0 + 45), (x0 + 85, y0 + 45)], fill=(3, 105, 161), width=4)
    draw.text((x0 + 95, y0 + 35), "Dry Road (f=0.35, tr=2.5s)", fill=(15, 23, 42), font=f_axis)
    draw.line([(x0 + 40, y0 + 78), (x0 + 85, y0 + 78)], fill=(220, 38, 38), width=4)
    draw.text((x0 + 95, y0 + 68), "Monsoon Wet (f=0.25, tr=2.8s)", fill=(15, 23, 42), font=f_axis)

    img.save(out)
    return out


if __name__ == "__main__":
    p1 = make_real_detection_figure()
    p2 = make_irc73_ssd_plot()
    print(f"Generated figures: {p1.name}, {p2.name}")
