"""Reproducible ablation benchmark: Baseline vs. GraminVega-Pro (Glare Suppression + SSD95)."""

import json
import time
from pathlib import Path
import cv2
import numpy as np
import yaml

from src.physics import RoadConditions, assess_vehicle_risk
from src.tracker import MonocularSpeedTracker
from src.video_gen import generate_all_scenarios
from src.weather import estimate_weather


def _eval_single_mode(gt: dict, cfg: dict, glare_suppression: bool) -> dict:
    cam = cfg["camera"]
    results = {}
    for name, meta in gt.items():
        cap = cv2.VideoCapture(meta["video_path"])
        tracker = MonocularSpeedTracker(
            frame_width=int(cam["width"]),
            frame_height=int(cam["height"]),
            fps=float(cam["fps"]),
            src_norm=cam["src_norm"],
            road_width_m=float(cam["road_width_m"]),
            road_length_m=float(cam["road_length_m"]),
            glare_suppression=glare_suppression,
        )

        true_speeds = [v["true_speed_kmh"] for v in meta["vehicles"]]
        track_medians = {}
        track_stds = {}
        frame_times = []
        detected_weather = set()
        alerts_triggered = 0

        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t0 = time.perf_counter()
            w = estimate_weather(frame, base_sight_m=meta["available_sight_m"])
            detected_weather.add(w.condition)
            tracks = tracker.step(frame)
            frame_times.append(time.perf_counter() - t0)

            cond = RoadConditions(
                available_sight_m=w.effective_sight_m,
                friction=w.recommended_friction,
                grade=float(cfg["site"]["road_grade"]),
                reaction_time_s=w.recommended_reaction_s,
            )
            for trk in tracks:
                track_medians.setdefault(trk.track_id, []).append(trk.speed_kmh)
                track_stds.setdefault(trk.track_id, []).append(trk.speed_std_kmh)
                risk = assess_vehicle_risk(
                    trk.speed_kmh,
                    max(0.0, trk.pos_m[1]),
                    cond,
                    speed_std_kmh=trk.speed_std_kmh,
                    vehicle_class=trk.vehicle_class,
                )
                if risk.risk_level == "CRITICAL":
                    alerts_triggered += 1

        cap.release()

        est_speeds = [float(np.median(spds)) for spds in track_medians.values() if len(spds) >= 5]
        mean_std = round(float(np.mean([np.median(s) for s in track_stds.values()])), 2) if track_stds else 0.0
        errors = []
        matched = 0
        used = set()
        for ts in true_speeds:
            best_err = 999.0
            best_idx = -1
            for idx, es in enumerate(est_speeds):
                if idx in used:
                    continue
                err = abs(ts - es)
                if err < best_err:
                    best_err = err
                    best_idx = idx
            if best_idx >= 0 and best_err < 25.0:
                used.add(best_idx)
                errors.append(best_err)
                matched += 1

        results[name] = {
            "title": meta["title"],
            "vehicles_total": len(true_speeds),
            "vehicles_matched": matched,
            "detection_recall": round(matched / max(1, len(true_speeds)), 2),
            "speed_mae_kmh": round(float(np.mean(errors)), 2) if errors else None,
            "mean_kalman_std_kmh": mean_std,
            "avg_fps": round(1.0 / max(1e-5, float(np.mean(frame_times))), 1) if frame_times else 0.0,
            "weather_detected": sorted(detected_weather),
            "critical_alerts_frames": alerts_triggered,
        }
    return results


def run_evaluation() -> dict:
    root = Path(__file__).resolve().parent
    data_dir = root / "data" / "scenarios"
    gt = generate_all_scenarios(data_dir)
    cfg = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))

    baseline = _eval_single_mode(gt, cfg, glare_suppression=False)
    pro = _eval_single_mode(gt, cfg, glare_suppression=True)

    # Save primary (GraminVega-Pro) results for dashboard & full ablation JSON
    (root / "data" / "benchmark_results.json").write_text(json.dumps(pro, indent=2), encoding="utf-8")
    ablation = {"baseline_no_glare_suppression": baseline, "graminvega_pro": pro}
    (root / "data" / "ablation_results.json").write_text(json.dumps(ablation, indent=2), encoding="utf-8")

    print("=== GRAMINVEGA-PRO BENCHMARK ===")
    print(json.dumps(pro, indent=2))
    print("\n=== NIGHT GLARE ABLATION (MAE km/h) ===")
    print(
        f"Baseline (No Glare Suppression): {baseline['night_glare']['speed_mae_kmh']} km/h | "
        f"GraminVega-Pro (CLAHE + Specular Clamp): {pro['night_glare']['speed_mae_kmh']} km/h"
    )
    return ablation


if __name__ == "__main__":
    run_evaluation()
