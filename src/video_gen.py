"""Realistic multi-condition Indian rural highway scenario generator with ground truth."""

import json
from pathlib import Path
from typing import Dict, List, Tuple
import cv2
import numpy as np


SCENARIO_SPECS = {
    "clear_day_curve": {
        "title": "Clear Day - Blind Curve (NH-55 Rural)",
        "mode": "day",
        "available_sight_m": 65.0,
        "vehicles": [
            {"id": "SUV_1", "type": "car", "lane_x": 2.0, "start_y": 85.0, "speed_kmh": 88.0, "t_start": 0.4, "color": (205, 210, 220)},
            {"id": "CAR_2", "type": "car", "lane_x": 5.1, "start_y": 5.0, "speed_kmh": -52.0, "t_start": 1.2, "color": (165, 95, 55)},
            {"id": "MOTO_3", "type": "bike", "lane_x": 1.6, "start_y": 82.0, "speed_kmh": 44.0, "t_start": 4.2, "color": (45, 50, 195)},
            {"id": "TRACTOR_4", "type": "truck", "lane_x": 2.2, "start_y": 86.0, "speed_kmh": 26.0, "t_start": 5.8, "color": (40, 130, 55)},
        ],
    },
    "night_glare": {
        "title": "Unlit Night - Oncoming High-Beam Glare",
        "mode": "night_glare",
        "available_sight_m": 47.0,
        "vehicles": [
            {"id": "TRUCK_1", "type": "truck", "lane_x": 2.1, "start_y": 85.0, "speed_kmh": 78.0, "t_start": 0.5, "color": (75, 80, 95)},
            {"id": "BIKE_2", "type": "bike", "lane_x": 1.5, "start_y": 82.0, "speed_kmh": 48.0, "t_start": 4.5, "color": (60, 65, 160)},
        ],
    },
    "monsoon_fog": {
        "title": "Monsoon Rain & Fog - Wet Curve (f=0.25)",
        "mode": "fog_rain",
        "available_sight_m": 42.0,
        "vehicles": [
            {"id": "CAR_1", "type": "car", "lane_x": 2.1, "start_y": 85.0, "speed_kmh": 72.0, "t_start": 0.5, "color": (185, 190, 195)},
            {"id": "BIKE_2", "type": "bike", "lane_x": 1.7, "start_y": 82.0, "speed_kmh": 38.0, "t_start": 4.4, "color": (55, 80, 175)},
        ],
    },
    "occlusion_village": {
        "title": "Rural Market Crossing - Partial Occlusion",
        "mode": "occlusion",
        "available_sight_m": 55.0,
        "vehicles": [
            {"id": "BUS_1", "type": "truck", "lane_x": 2.3, "start_y": 85.0, "speed_kmh": 64.0, "t_start": 0.5, "color": (50, 135, 205)},
            {"id": "CAR_2", "type": "car", "lane_x": 1.8, "start_y": 88.0, "speed_kmh": 74.0, "t_start": 1.0, "color": (195, 200, 205)},
        ],
    },
}


def _build_world_to_pixel(w: int = 640, h: int = 360) -> np.ndarray:
    src_norm = [[0.40, 0.44], [0.60, 0.44], [0.88, 0.92], [0.12, 0.92]]
    img_pts = np.array([[p[0] * w, p[1] * h] for p in src_norm], dtype=np.float32)
    world_pts = np.array([[0.0, 90.0], [7.0, 90.0], [7.0, 0.0], [0.0, 0.0]], dtype=np.float32)
    return cv2.getPerspectiveTransform(world_pts, img_pts)


def _world_to_px(H: np.ndarray, x_m: float, y_m: float) -> Tuple[int, int]:
    pt = np.array([[[x_m, y_m]]], dtype=np.float32)
    out = cv2.perspectiveTransform(pt, H)
    return int(round(out[0, 0, 0])), int(round(out[0, 0, 1]))


def _draw_road_background(w: int, h: int, H: np.ndarray, mode: str, rng: np.random.Generator) -> np.ndarray:
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    horizon_y = int(0.44 * h)

    # Vertical sky & terrain gradients
    for y in range(horizon_y):
        t = y / float(max(1, horizon_y - 1))
        if "night" in mode:
            col = (int(14 + 12 * t), int(14 + 10 * t), int(22 + 12 * t))
        elif mode == "fog_rain":
            col = (int(145 + 30 * t), int(152 + 28 * t), int(156 + 26 * t))
        else:
            col = (int(220 - 15 * t), int(175 + 25 * t), int(115 + 75 * t))
        frame[y, :] = col

    for y in range(horizon_y, h):
        t = (y - horizon_y) / float(max(1, h - horizon_y - 1))
        if "night" in mode:
            col = (int(18 + 8 * t), int(22 + 10 * t), int(18 + 6 * t))
        elif mode == "fog_rain":
            col = (int(78 - 10 * t), int(88 - 10 * t), int(76 - 8 * t))
        else:
            col = (int(58 + 18 * t), int(98 + 16 * t), int(55 + 14 * t))
        frame[y, :] = col

    # Add realistic ground/grass texture
    ground_noise = rng.integers(-10, 11, size=(h - horizon_y, w, 1), dtype=np.int16)
    g_slice = frame[horizon_y:, :].astype(np.int16) + ground_noise
    frame[horizon_y:, :] = np.clip(g_slice, 0, 255).astype(np.uint8)

    # Gravel road shoulders
    shoulder_poly = np.array(
        [_world_to_px(H, -1.2, 90.0), _world_to_px(H, 8.2, 90.0), _world_to_px(H, 8.2, 0.0), _world_to_px(H, -1.2, 0.0)],
        dtype=np.int32,
    )
    sh_col = (34, 34, 38) if "night" in mode else (95, 92, 86)
    cv2.fillPoly(frame, [shoulder_poly], sh_col)

    # Textured asphalt surface
    road_mask = np.zeros((h, w), dtype=np.uint8)
    road_poly = np.array(
        [_world_to_px(H, 0.0, 90.0), _world_to_px(H, 7.0, 90.0), _world_to_px(H, 7.0, 0.0), _world_to_px(H, 0.0, 0.0)],
        dtype=np.int32,
    )
    cv2.fillPoly(road_mask, [road_poly], 255)
    asphalt_base = np.array([34, 34, 38] if "night" in mode else [64, 66, 70], dtype=np.int16)
    asp_noise = rng.integers(-9, 10, size=(h, w, 1), dtype=np.int16)
    asphalt_img = np.clip(asphalt_base + asp_noise, 0, 255).astype(np.uint8)
    frame[road_mask == 255] = asphalt_img[road_mask == 255]

    # Subtle tire wear tracks in both lanes
    for lx in (1.4, 2.5, 4.5, 5.6):
        cv2.line(frame, _world_to_px(H, lx, 0.0), _world_to_px(H, lx, 90.0), (54, 56, 60) if "night" not in mode else (28, 28, 32), 6)

    # White edge lines & dashed yellow center line
    edge_col = (195, 195, 195) if "night" not in mode else (95, 95, 105)
    cv2.line(frame, _world_to_px(H, 0.15, 0.0), _world_to_px(H, 0.15, 90.0), edge_col, 2, cv2.LINE_AA)
    cv2.line(frame, _world_to_px(H, 6.85, 0.0), _world_to_px(H, 6.85, 90.0), edge_col, 2, cv2.LINE_AA)
    for y_m in range(2, 88, 8):
        cv2.line(frame, _world_to_px(H, 3.5, y_m), _world_to_px(H, 3.5, y_m + 4), (35, 185, 225) if "night" not in mode else (25, 110, 140), 2, cv2.LINE_AA)

    # Roadside trees & blind-curve chevron signposts
    if "night" not in mode:
        for tx, ty, rad in [(42, horizon_y - 16, 26), (72, horizon_y - 8, 18), (585, horizon_y - 14, 24), (555, horizon_y - 6, 16)]:
            cv2.rectangle(frame, (tx - 4, ty), (tx + 4, ty + 34), (45, 55, 70), -1)
            cv2.circle(frame, (tx, ty), rad, (28, 82, 34), -1)
            cv2.circle(frame, (tx - 5, ty - 5), int(rad * 0.65), (38, 102, 42), -1)
        # Yellow/black blind curve chevron sign
        cv2.line(frame, (96, horizon_y - 2), (96, horizon_y + 34), (120, 120, 125), 2)
        cv2.rectangle(frame, (84, horizon_y - 22), (108, horizon_y - 2), (0, 195, 245), -1)
        cv2.rectangle(frame, (84, horizon_y - 22), (108, horizon_y - 2), (20, 20, 20), 1)
        cv2.polylines(frame, [np.array([[91, horizon_y - 17], [100, horizon_y - 12], [91, horizon_y - 7]])], False, (15, 15, 15), 2)
    return frame


def _draw_vehicle(frame: np.ndarray, H: np.ndarray, x_m: float, y_m: float, vtype: str, color: Tuple[int, int, int], mode: str) -> None:
    cx, cy = _world_to_px(H, x_m, y_m)
    scale = max(0.24, min(1.38, 1.25 - (y_m / 95.0)))
    if vtype == "truck":
        vw, vh = int(72 * scale), int(62 * scale)
    elif vtype == "bike":
        vw, vh = int(22 * scale), int(34 * scale)
    else:
        vw, vh = int(54 * scale), int(40 * scale)

    x1, y1 = cx - vw // 2, cy - vh
    x2, y2 = cx + vw // 2, cy

    # Soft ground shadow
    sh_ov = frame.copy()
    cv2.ellipse(sh_ov, (cx, cy + max(1, int(3 * scale))), (max(6, vw // 2 + 4), max(3, int(6 * scale))), 0, 0, 360, (15, 15, 15), -1)
    cv2.addWeighted(sh_ov, 0.45, frame, 0.55, 0, frame)

    # Tires
    tw = max(3, int(8 * scale))
    th = max(4, int(9 * scale))
    cv2.rectangle(frame, (x1 + 2, y2 - th), (x1 + 2 + tw, y2), (20, 20, 22), -1)
    cv2.rectangle(frame, (x2 - 2 - tw, y2 - th), (x2 - 2, y2), (20, 20, 22), -1)

    body_col = tuple(max(14, c // 4) for c in color) if "night" in mode else color
    darker = tuple(max(10, int(c * 0.72)) for c in body_col)

    # Lower chassis + upper cabin
    split_y = y1 + max(4, int(vh * 0.42))
    cv2.rectangle(frame, (x1, split_y), (x2, y2 - max(2, th // 2)), body_col, -1)
    cv2.rectangle(frame, (x1, split_y), (x2, y2 - max(2, th // 2)), (25, 25, 28), 1)

    inset = max(2, vw // 8) if vtype != "truck" else max(1, vw // 16)
    cv2.rectangle(frame, (x1 + inset, y1), (x2 - inset, split_y), darker, -1)
    # Windshield with subtle sky reflection
    wy1 = y1 + max(2, int(vh * 0.08))
    wy2 = split_y - max(1, int(vh * 0.05))
    cv2.rectangle(frame, (x1 + inset + 2, wy1), (x2 - inset - 2, wy2), (55, 72, 88) if "night" not in mode else (22, 26, 35), -1)

    # Headlights / taillights
    hy = y2 - max(5, vh // 4)
    if "night" in mode:
        # Volumetric road headlight cones
        if mode == "night_glare":
            cone = frame.copy()
            pts = np.array([[x1 + 6, hy], [x2 - 6, hy], [cx + int(55 * scale), cy + int(45 * scale)], [cx - int(55 * scale), cy + int(45 * scale)]], dtype=np.int32)
            cv2.fillPoly(cone, [pts], (210, 230, 255))
            cv2.addWeighted(cone, 0.22, frame, 0.78, 0, frame)
            cv2.circle(cone, (cx, hy), max(12, int(30 * scale)), (255, 255, 255), -1)
            cv2.addWeighted(cone, 0.28, frame, 0.72, 0, frame)
        cv2.circle(frame, (x1 + max(4, vw // 5), hy), max(2, int(5 * scale)), (240, 250, 255), -1)
        cv2.circle(frame, (x2 - max(4, vw // 5), hy), max(2, int(5 * scale)), (240, 250, 255), -1)
    else:
        cv2.rectangle(frame, (x1 + 3, hy - 2), (x1 + max(6, vw // 6), hy + 2), (230, 240, 250), -1)
        cv2.rectangle(frame, (x2 - max(6, vw // 6), hy - 2), (x2 - 3, hy + 2), (230, 240, 250), -1)


def generate_all_scenarios(out_dir: Path, fps: int = 25, duration_s: float = 10.0) -> Dict:
    """Generate all 4 benchmark MP4 videos and return ground-truth metadata."""
    out_dir.mkdir(parents=True, exist_ok=True)
    w, h = 640, 360
    H = _build_world_to_pixel(w, h)
    total_frames = int(fps * duration_s)
    gt_summary: Dict[str, dict] = {}
    rng = np.random.default_rng(42)

    for name, spec in SCENARIO_SPECS.items():
        video_path = out_dir / f"{name}.mp4"
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(video_path), fourcc, fps, (w, h))
        mode = spec["mode"]
        bg = _draw_road_background(w, h, H, mode, rng)

        for fi in range(total_frames):
            t = fi / float(fps)
            frame = bg.copy()

            active = []
            for v in spec["vehicles"]:
                if t < v["t_start"]:
                    continue
                dt = t - v["t_start"]
                y_m = v["start_y"] - (v["speed_kmh"] / 3.6) * dt
                if -5.0 <= y_m <= 90.0:
                    active.append((y_m, v))
            active.sort(key=lambda item: item[0], reverse=True)

            for y_m, v in active:
                _draw_vehicle(frame, H, v["lane_x"], y_m, v["type"], v["color"], mode)

            if mode == "occlusion":
                # Roadside concrete bus-shelter pillar causing partial occlusion
                cv2.rectangle(frame, (175, 165), (215, 290), (88, 76, 68), -1)
                cv2.rectangle(frame, (170, 158), (222, 168), (60, 62, 68), -1)

            if mode == "fog_rain":
                fog_layer = np.full_like(frame, (182, 188, 190))
                cv2.addWeighted(frame, 0.58, fog_layer, 0.42, 0, frame)
                for _ in range(95):
                    rx = int(rng.integers(0, w))
                    ry = int(rng.integers(0, h - 18))
                    cv2.line(frame, (rx, ry), (rx - 4, ry + 14), (215, 220, 225), 1)

            # Subtle CCTV timestamp footer
            cv2.putText(frame, f"CAM-01 NH55-KM42 | {t:05.2f}s", (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (215, 220, 225), 1, cv2.LINE_AA)
            writer.write(frame)

        writer.release()
        gt_summary[name] = {
            "title": spec["title"],
            "video_path": str(video_path),
            "mode": mode,
            "available_sight_m": spec["available_sight_m"],
            "vehicles": [
                {
                    "id": v["id"],
                    "type": v["type"],
                    "true_speed_kmh": abs(v["speed_kmh"]),
                    "t_start": v["t_start"],
                }
                for v in spec["vehicles"]
            ],
        }

    gt_path = out_dir / "ground_truth.json"
    gt_path.write_text(json.dumps(gt_summary, indent=2), encoding="utf-8")
    return gt_summary
