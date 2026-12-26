"""Generate a 45-second (< 2 min) Demo Video using 100% real highway footage + YOLOv8n + live HUD."""

from pathlib import Path
import cv2
import numpy as np
import yaml

from src.physics import RoadConditions, assess_vehicle_risk, safe_speed_for_sight_kmh
from src.tracker import MonocularSpeedTracker
from src.weather import estimate_weather

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "submission_package" / "03_Demo_Video_GraminVega.mp4"


def main() -> None:
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    cam = cfg["camera"]
    vid_path = ROOT / "data" / "scenarios" / "real_highway.mp4"

    # Output 960x540 (640x360 live real video + 320px telemetry HUD + top/bottom bars)
    W, H = 960, 540
    fps = 25
    writer = cv2.VideoWriter(str(OUT_MP4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))

    cap = cv2.VideoCapture(str(vid_path))
    tracker = MonocularSpeedTracker(
        frame_width=640,
        frame_height=360,
        fps=float(cam["fps"]),
        src_norm=cam["src_norm"],
        road_width_m=float(cam["road_width_m"]),
        road_length_m=float(cam["road_length_m"]),
    )
    base_sight = float(cfg["site"]["available_sight_distance_m"])
    grade = float(cfg["site"]["road_grade"])

    max_frames = fps * 42  # 42 seconds of real footage
    fi = 0
    while fi < max_frames:
        ok, frame = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        frame = cv2.resize(frame, (640, 360))
        t_sec = fi / float(fps)

        weather = estimate_weather(frame, base_sight_m=base_sight)
        cond = RoadConditions(
            available_sight_m=weather.effective_sight_m,
            friction=weather.recommended_friction,
            grade=grade,
            reaction_time_s=weather.recommended_reaction_s,
        )
        safe_spd = safe_speed_for_sight_kmh(cond.available_sight_m, cond.friction, cond.grade, cond.reaction_time_s)
        tracks = tracker.step(frame)

        top_level = "SAFE"
        max_spd = 0.0
        max_ssd95 = 0.0
        for trk in tracks:
            x, y, bw, bh = trk.bbox
            risk = assess_vehicle_risk(trk.speed_kmh, max(0.0, trk.pos_m[1]), cond, trk.speed_std_kmh, trk.vehicle_class)
            if risk.speed_kmh > max_spd:
                max_spd = risk.speed_kmh
                max_ssd95 = risk.stopping_distance_95_m
            if risk.risk_level == "CRITICAL":
                col = (45, 45, 240)
                top_level = "CRITICAL"
            elif risk.risk_level == "CAUTION":
                col = (0, 185, 255)
                if top_level == "SAFE":
                    top_level = "CAUTION"
            else:
                col = (60, 210, 90)
            cv2.rectangle(frame, (x, y), (x + bw, y + bh), col, 2)
            cls_tag = {"two_wheeler": "2W", "car": "CAR", "heavy_vehicle": "HV"}.get(trk.vehicle_class, "VEH")
            lbl = f"#{trk.track_id} {cls_tag} {risk.speed_kmh:.0f}km/h | SSD95:{risk.stopping_distance_95_m:.0f}m"
            cv2.rectangle(frame, (x, max(0, y - 18)), (min(640, x + 235), y), col, -1)
            cv2.putText(frame, lbl, (x + 3, max(12, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)

        # Compose 960x540 Command Center Frame
        canvas = np.full((H, W, 3), (11, 15, 23), dtype=np.uint8)
        # Top Header
        cv2.rectangle(canvas, (0, 0), (W, 56), (16, 23, 35), -1)
        cv2.putText(canvas, "GraminVega-Pro | YOLOv8n + Kalman SSD95 Edge-AI System", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (56, 189, 248), 2, cv2.LINE_AA)

        # Place real 640x360 video on left
        canvas[76:436, 20:660] = frame

        # Right Telemetry Sidebar
        cv2.rectangle(canvas, (680, 76), (940, 436), (16, 23, 35), -1)
        b_col = (40, 40, 220) if top_level == "CRITICAL" else ((0, 155, 230) if top_level == "CAUTION" else (34, 150, 70))
        cv2.rectangle(canvas, (692, 90), (928, 146), b_col, -1)
        cv2.putText(canvas, f"BEACON: {top_level}", (704, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (255, 255, 255), 2, cv2.LINE_AA)

        metrics = [
            f"Vehicles Tracked: {len(tracks)}",
            f"Peak Speed: {max_spd:.1f} km/h",
            f"Peak SSD95: {max_ssd95:.1f} m",
            f"Sight Limit: {cond.available_sight_m:.0f} m",
            f"Safe Speed: <= {safe_spd:.0f} km/h",
            f"Weather: {weather.condition}",
            f"Friction (f): {cond.friction}",
            "Node Cost: Rs. 4,200",
            "Radar Cost: Rs. 8,00,000+",
        ]
        y_m = 180
        for m in metrics:
            cv2.putText(canvas, m, (700, y_m), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (226, 232, 240), 1, cv2.LINE_AA)
            y_m += 28

        # Bottom Story Caption Bar (Problem -> Solution -> Impact)
        cv2.rectangle(canvas, (0, 456), (W, H), (16, 23, 35), -1)
        if t_sec < 10.0:
            cap_txt = "PROBLEM: 70.8% of Indian road deaths are rural; ~70% involve over-speeding on blind curves."
        elif t_sec < 30.0:
            cap_txt = "SOLUTION: YOLOv8n + Kalman SSD95 predicts braking distance & flashes solar beacon BEFORE curve."
        else:
            cap_txt = "IMPACT: 190x cheaper (Rs. 4,200 vs Rs. 8L) | Live: graminvega-road-safety.vercel.app"
        cv2.putText(canvas, cap_txt, (20, 504), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (240, 248, 255), 1, cv2.LINE_AA)

        writer.write(canvas)
        fi += 1

    cap.release()
    writer.release()
    print(f"Created {OUT_MP4.name} ({round(OUT_MP4.stat().st_size / 1024, 1)} KB)")


if __name__ == "__main__":
    main()
