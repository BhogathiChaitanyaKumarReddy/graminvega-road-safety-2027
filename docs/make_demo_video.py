"""Generate a 55-second (< 2 min) working PoC Demo Video directly from GraminVega's pipeline."""

from pathlib import Path
import cv2
import numpy as np
import yaml

from src.physics import RoadConditions, assess_vehicle_risk, safe_speed_for_sight_kmh
from src.tracker import MonocularSpeedTracker
from src.weather import estimate_weather

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "submission_package" / "03_Demo_Video_GraminVega.mp4"


def _banner_frame(w: int, h: int, title: str, lines: list[str], accent=(56, 189, 248)) -> np.ndarray:
    img = np.full((h, w, 3), (12, 16, 24), dtype=np.uint8)
    cv2.rectangle(img, (0, 0), (w, 6), accent, -1)
    cv2.putText(img, title, (42, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.85, accent, 2, cv2.LINE_AA)
    y = 140
    for line in lines:
        cv2.putText(img, line, (42, y), cv2.FONT_HERSHEY_SIMPLEX, 0.54, (230, 236, 245), 1, cv2.LINE_AA)
        y += 38
    cv2.putText(img, "GraminVega | Theme 1: Safer Speeds on Rural Roads & Highways", (42, h - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (140, 155, 175), 1, cv2.LINE_AA)
    return img


def _render_clip(writer: cv2.VideoWriter, video_path: Path, max_frames: int, subtitle: str, cfg: dict) -> None:
    cam = cfg["camera"]
    w, h = 640, 360
    cap = cv2.VideoCapture(str(video_path))
    tracker = MonocularSpeedTracker(
        frame_width=w,
        frame_height=h,
        fps=float(cam["fps"]),
        src_norm=cam["src_norm"],
        road_width_m=float(cam["road_width_m"]),
        road_length_m=float(cam["road_length_m"]),
    )
    base_sight = float(cfg["site"]["available_sight_distance_m"])
    grade = float(cfg["site"]["road_grade"])

    count = 0
    while count < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.resize(frame, (w, h))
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
        for trk in tracks:
            x, y, bw, bh = trk.bbox
            risk = assess_vehicle_risk(trk.speed_kmh, max(0.0, trk.pos_m[1]), cond, trk.speed_std_kmh, trk.vehicle_class)
            if risk.risk_level == "CRITICAL":
                col = (40, 40, 245)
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
            cv2.rectangle(frame, (x, max(0, y - 18)), (min(w, x + 235), y), col, -1)
            cv2.putText(frame, lbl, (x + 3, max(12, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)

        hud_col = (30, 30, 200) if top_level == "CRITICAL" else ((0, 130, 200) if top_level == "CAUTION" else (30, 110, 45))
        cv2.rectangle(frame, (0, 0), (w, 28), hud_col, -1)
        cv2.putText(frame, f"{subtitle} | BEACON: {top_level} | Safe <= {safe_spd:.0f} km/h", (10, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.43, (255, 255, 255), 1, cv2.LINE_AA)
        writer.write(frame)
        count += 1
    cap.release()


def main() -> None:
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    fps = 25
    w, h = 640, 360
    writer = cv2.VideoWriter(str(OUT_MP4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    # 1. Problem (8s)
    f_prob = _banner_frame(
        w, h,
        "THE PROBLEM: RURAL BLIND CURVES",
        [
            "70.8% of India's road deaths happen in rural areas (2024).",
            "~70% of crashes are linked to over-speeding.",
            "Radar gantries cost Rs. 8,00,000+ & only penalize AFTER crashes.",
            "GraminVega: Rs. 4,200 Solar Edge-AI Proactive Curve Beacon.",
        ],
        accent=(80, 120, 255),
    )
    for _ in range(fps * 8):
        writer.write(f_prob)

    # 2. Live Working PoC (35s across Real Highway + Monsoon Fog + Night Glare)
    _render_clip(writer, ROOT / "data" / "scenarios" / "real_highway.mp4", fps * 15, "LIVE YOLOv8n + KALMAN SSD95", cfg)
    _render_clip(writer, ROOT / "data" / "scenarios" / "monsoon_fog.mp4", fps * 10, "MONSOON FOG (f=0.25)", cfg)
    _render_clip(writer, ROOT / "data" / "scenarios" / "night_glare.mp4", fps * 10, "NIGHT GLARE SUPPRESSION", cfg)

    # 3. Impact & Next Steps (10s)
    f_imp = _banner_frame(
        w, h,
        "IMPACT & DEPLOYMENT ECONOMICS",
        [
            "Night Glare Ablation: 14.48 -> 11.15 km/h MAE (-23% error).",
            "190x Cheaper: Rs. 4,200 Solar Node vs Rs. 8,00,000+ Radar.",
            "Live App: https://graminvega-road-safety.vercel.app",
            "Next: 10-Node Field Pilot on NH-55 Odisha Blind Curves.",
        ],
        accent=(90, 210, 120),
    )
    for _ in range(fps * 10):
        writer.write(f_imp)

    writer.release()
    print(f"Created {OUT_MP4.name} ({round(OUT_MP4.stat().st_size / 1024, 1)} KB)")


if __name__ == "__main__":
    main()
