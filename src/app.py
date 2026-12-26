"""FastAPI backend for GraminVega Edge-AI Speed & Blind-Curve Warning System."""

from contextlib import asynccontextmanager
import json
import time
from pathlib import Path
from typing import Dict, List
import cv2
import numpy as np
import yaml
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from src.beacon_hw import HardwareBeaconBridge
from src.physics import RoadConditions, assess_vehicle_risk, detect_crash_event, safe_speed_for_sight_kmh
from src.tracker import MonocularSpeedTracker
from src.video_gen import SCENARIO_SPECS, generate_all_scenarios
from src.weather import estimate_weather

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data" / "scenarios"
WEB_DIR = ROOT_DIR / "web"
CONFIG_PATH = ROOT_DIR / "config.yaml"

def _ensure_scenarios() -> None:
    gt_file = DATA_DIR / "ground_truth.json"
    if not gt_file.exists():
        generate_all_scenarios(DATA_DIR)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_scenarios()
    yield


app = FastAPI(title="GraminVega Edge-AI Road Safety", version="1.0.0", lifespan=lifespan)
BEACON_HW = HardwareBeaconBridge()
PREV_SPEEDS: Dict[int, tuple[float, float]] = {}

# Shared runtime telemetry state
STATE: Dict = {
    "scenario": "real_highway" if (DATA_DIR / "real_highway.mp4").exists() else "clear_day_curve",
    "custom_video": None,
    "weather": {
        "condition": "CLEAR_DAY",
        "effective_sight_m": 65.0,
        "friction": 0.35,
        "safe_speed_kmh": 54.0,
    },
    "beacon": {
        "level": "SAFE",
        "message": "Monitoring approaching traffic...",
        "active_vehicles": 0,
        "max_speed_kmh": 0.0,
        "max_ssd_m": 0.0,
    },
    "fps": 25.0,
    "tracks": [],
    "events": [],
}


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        return yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "site": {"available_sight_distance_m": 65.0, "road_grade": -0.02},
        "camera": {"fps": 25, "width": 640, "height": 360, "road_width_m": 7.0, "road_length_m": 90.0},
    }


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    html_path = WEB_DIR / "index.html"
    return html_path.read_text(encoding="utf-8")


@app.get("/api/scenarios")
def list_scenarios() -> JSONResponse:
    _ensure_scenarios()
    items = []
    if (DATA_DIR / "real_highway.mp4").exists():
        items.append({"id": "real_highway", "title": "Real Highway CCTV (YOLOv8n Live)", "mode": "day"})
    items.extend([{"id": k, "title": v["title"], "mode": v["mode"]} for k, v in SCENARIO_SPECS.items()])
    return JSONResponse({"scenarios": items, "current": STATE["scenario"]})


@app.post("/api/scenario/{scenario_id}")
def select_scenario(scenario_id: str) -> JSONResponse:
    if scenario_id != "real_highway" and scenario_id not in SCENARIO_SPECS:
        return JSONResponse({"error": "Unknown scenario"}, status_code=404)
    STATE["scenario"] = scenario_id
    STATE["custom_video"] = None
    STATE["events"] = []
    return JSONResponse({"status": "ok", "scenario": scenario_id})


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)) -> JSONResponse:
    upload_dir = ROOT_DIR / "data" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / (file.filename or "custom.mp4")
    dest.write_bytes(await file.read())
    STATE["custom_video"] = str(dest)
    STATE["events"] = []
    return JSONResponse({"status": "ok", "path": str(dest)})


@app.get("/api/telemetry")
def get_telemetry() -> JSONResponse:
    return JSONResponse(STATE)


@app.get("/api/benchmarks")
def get_benchmarks() -> JSONResponse:
    bench_path = ROOT_DIR / "data" / "benchmark_results.json"
    if bench_path.exists():
        return JSONResponse(json.loads(bench_path.read_text(encoding="utf-8")))
    return JSONResponse({"status": "not_run", "message": "Run evaluate.py to generate benchmarks."})


def _annotate_frame(frame: np.ndarray, tracker: MonocularSpeedTracker, cfg: dict) -> np.ndarray:
    t0 = time.perf_counter()
    base_sight = float(cfg["site"].get("available_sight_distance_m", 65.0))
    grade = float(cfg["site"].get("road_grade", -0.02))

    weather = estimate_weather(frame, base_sight_m=base_sight)
    cond = RoadConditions(
        available_sight_m=weather.effective_sight_m,
        friction=weather.recommended_friction,
        grade=grade,
        reaction_time_s=weather.recommended_reaction_s,
    )
    safe_spd = safe_speed_for_sight_kmh(
        cond.available_sight_m, cond.friction, cond.grade, cond.reaction_time_s
    )

    tracks = tracker.step(frame)
    vis = frame.copy()

    # Draw subtle calibrated ROI trapezoid
    cv2.polylines(vis, [tracker.src_poly], True, (80, 180, 255), 1, cv2.LINE_AA)

    top_level = "SAFE"
    top_msg = "All vehicles within safe stopping distance"
    max_spd = 0.0
    max_ssd = 0.0
    live_tracks = []

    for trk in tracks:
        x, y, bw, bh = trk.bbox
        dist_m = max(0.0, trk.pos_m[1])
        risk = assess_vehicle_risk(
            trk.speed_kmh,
            dist_m,
            cond,
            speed_std_kmh=trk.speed_std_kmh,
            vehicle_class=trk.vehicle_class,
        )
        now_t = time.monotonic()
        if trk.track_id in PREV_SPEEDS:
            p_spd, p_t = PREV_SPEEDS[trk.track_id]
            crash = detect_crash_event(p_spd, risk.speed_kmh, now_t - p_t, trk.pos_m, trk.vehicle_class)
            if crash is not None:
                STATE["events"].insert(0, {"time": time.strftime("%H:%M:%S"), "track_id": trk.track_id, **crash})
                STATE["events"] = STATE["events"][:12]
        PREV_SPEEDS[trk.track_id] = (risk.speed_kmh, now_t)
        live_tracks.append(
            {
                "id": trk.track_id,
                "x_m": round(trk.pos_m[0], 2),
                "y_m": round(trk.pos_m[1], 2),
                "speed_kmh": risk.speed_kmh,
                "std_kmh": risk.speed_std_kmh,
                "ssd95_m": risk.stopping_distance_95_m,
                "class": risk.vehicle_class,
                "risk": risk.risk_level,
            }
        )

        if risk.speed_kmh > max_spd:
            max_spd = risk.speed_kmh
            max_ssd = risk.stopping_distance_95_m

        if risk.risk_level == "CRITICAL":
            col = (40, 40, 245)
            top_level = "CRITICAL"
            top_msg = risk.alert_message
            if len(STATE["events"]) == 0 or STATE["events"][0]["track_id"] != trk.track_id:
                STATE["events"].insert(
                    0,
                    {
                        "time": time.strftime("%H:%M:%S"),
                        "track_id": trk.track_id,
                        "speed_kmh": risk.speed_kmh,
                        "ssd_m": risk.stopping_distance_95_m,
                        "sight_m": cond.available_sight_m,
                        "condition": weather.condition,
                        "level": "CRITICAL",
                    },
                )
                STATE["events"] = STATE["events"][:12]
        elif risk.risk_level == "CAUTION":
            col = (0, 185, 255)
            if top_level == "SAFE":
                top_level = "CAUTION"
                top_msg = risk.alert_message
        else:
            col = (60, 210, 90)

        cv2.rectangle(vis, (x, y), (x + bw, y + bh), col, 2)
        cls_tag = {"two_wheeler": "2W", "car": "CAR", "heavy_vehicle": "HV"}.get(trk.vehicle_class, "VEH")
        label = f"#{trk.track_id} {cls_tag} | {risk.speed_kmh:.0f}+-{risk.speed_std_kmh:.0f}km/h | SSD95:{risk.stopping_distance_95_m:.0f}m"
        cv2.rectangle(vis, (x, max(0, y - 20)), (min(vis.shape[1], x + 285), y), col, -1)
        cv2.putText(vis, label, (x + 4, max(13, y - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (255, 255, 255), 1, cv2.LINE_AA)

    # Top HUD bar on video
    hud_col = (30, 30, 200) if top_level == "CRITICAL" else ((0, 130, 200) if top_level == "CAUTION" else (30, 110, 45))
    cv2.rectangle(vis, (0, 0), (vis.shape[1], 28), hud_col, -1)
    cv2.putText(
        vis,
        f"BEACON: {top_level} | {weather.condition} | Safe <= {safe_spd:.0f} km/h | Sight {cond.available_sight_m:.0f}m",
        (10, 19),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (255, 255, 255),
        1,
        cv2.LINE_AA,
    )

    elapsed = max(1e-4, time.perf_counter() - t0)
    STATE["weather"] = {
        "condition": weather.condition,
        "effective_sight_m": weather.effective_sight_m,
        "friction": weather.recommended_friction,
        "safe_speed_kmh": safe_spd,
    }
    beacon_cmd = BEACON_HW.send_state(top_level)
    STATE["beacon"] = {
        "level": top_level,
        "cmd": beacon_cmd,
        "message": top_msg,
        "active_vehicles": len(tracks),
        "max_speed_kmh": round(max_spd, 1),
        "max_ssd_m": round(max_ssd, 1),
    }
    STATE["tracks"] = live_tracks
    STATE["fps"] = round(min(60.0, 1.0 / elapsed), 1)
    return vis


def _video_generator():
    cfg = _load_config()
    cam = cfg["camera"]
    active_source = None
    cap = None
    tracker = None

    while True:
        target = STATE["custom_video"] or str(DATA_DIR / f"{STATE['scenario']}.mp4")
        if target != active_source or cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            active_source = target
            cap = cv2.VideoCapture(active_source)
            tracker = MonocularSpeedTracker(
                frame_width=int(cam.get("width", 640)),
                frame_height=int(cam.get("height", 360)),
                fps=float(cam.get("fps", 25)),
                src_norm=cam.get("src_norm"),
                road_width_m=float(cam.get("road_width_m", 7.0)),
                road_length_m=float(cam.get("road_length_m", 90.0)),
            )

        ok, frame = cap.read()
        if not ok:
            # Loop scenario cleanly with fresh tracker
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            tracker = MonocularSpeedTracker(
                frame_width=int(cam.get("width", 640)),
                frame_height=int(cam.get("height", 360)),
                fps=float(cam.get("fps", 25)),
                src_norm=cam.get("src_norm"),
                road_width_m=float(cam.get("road_width_m", 7.0)),
                road_length_m=float(cam.get("road_length_m", 90.0)),
            )
            continue

        frame = cv2.resize(frame, (int(cam.get("width", 640)), int(cam.get("height", 360))))
        annotated = _annotate_frame(frame, tracker, cfg)
        ok_jpg, buf = cv2.imencode(".jpg", annotated, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        if ok_jpg:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + buf.tobytes() + b"\r\n"
            )
        time.sleep(0.035)


@app.get("/video_feed")
def video_feed():
    return StreamingResponse(_video_generator(), media_type="multipart/x-mixed-replace; boundary=frame")
