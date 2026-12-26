"""Lightweight Vercel Serverless FastAPI for GraminVega IRC:73 SSD95 & Benchmarks."""

import json
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from src.physics import RoadConditions, assess_vehicle_risk, curve_safe_speed_lateral_kmh

ROOT_DIR = Path(__file__).resolve().parent.parent
app = FastAPI(title="GraminVega Vercel API", version="1.0.0")

CONDITION_PRESETS = {
    "CLEAR_DAY": {"friction": 0.35, "reaction_s": 2.5, "sight_scale": 1.0},
    "NIGHT_GLARE": {"friction": 0.32, "reaction_s": 3.0, "sight_scale": 0.72},
    "FOG_RAIN": {"friction": 0.25, "reaction_s": 2.8, "sight_scale": 0.65},
}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (Path(__file__).resolve().parent / "ui.html").read_text(encoding="utf-8")


@app.api_route("/real_highway.mp4", methods=["GET", "HEAD"])
def real_highway_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "real_highway.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/ghat_curve.mp4", methods=["GET", "HEAD"])
def ghat_curve_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "ghat_curve.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/market_crossing.mp4", methods=["GET", "HEAD"])
def market_crossing_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "market_crossing.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/nh655_dhenkanal.mp4", methods=["GET", "HEAD"])
def nh655_dhenkanal_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "nh655_dhenkanal.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/nh655_cuttack.mp4", methods=["GET", "HEAD"])
def nh655_cuttack_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "nh655_cuttack.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/nh48_mumbai_pune.mp4", methods=["GET", "HEAD"])
def nh48_mumbai_pune_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "nh48_mumbai_pune.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.api_route("/nh44_bengaluru_hosur.mp4", methods=["GET", "HEAD"])
def nh44_bengaluru_hosur_video() -> FileResponse:
    return FileResponse(
        Path(__file__).resolve().parent / "nh44_bengaluru_hosur.mp4",
        media_type="video/mp4",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=86400"},
    )


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "graminvega-vercel"})


@app.get("/api/benchmarks")
def get_benchmarks() -> JSONResponse:
    bench_path = ROOT_DIR / "data" / "benchmark_results.json"
    if bench_path.exists():
        return JSONResponse(json.loads(bench_path.read_text(encoding="utf-8")))
    return JSONResponse({})


@app.get("/api/corridors")
def get_corridors() -> JSONResponse:
    osm_path = ROOT_DIR / "data" / "osm_corridors.json"
    if osm_path.exists():
        return JSONResponse(json.loads(osm_path.read_text(encoding="utf-8")))
    return JSONResponse([])


@app.get("/api/simulate")
def simulate_risk(
    speed_kmh: float = Query(88.0, ge=5.0, le=180.0),
    sight_m: float = Query(65.0, ge=15.0, le=150.0),
    condition: str = Query("CLEAR_DAY"),
    vehicle_class: str = Query("car"),
    speed_std_kmh: float = Query(11.0, ge=0.0, le=25.0),
    radius_m: float = Query(90.0, ge=15.0, le=5000.0),
    vru_present: bool = Query(False),
) -> JSONResponse:
    preset = CONDITION_PRESETS.get(condition, CONDITION_PRESETS["CLEAR_DAY"])
    eff_sight = round(sight_m * preset["sight_scale"], 1)
    cond = RoadConditions(
        available_sight_m=eff_sight,
        friction=preset["friction"],
        grade=-0.02,
        reaction_time_s=preset["reaction_s"],
    )
    risk = assess_vehicle_risk(
        speed_kmh=speed_kmh,
        distance_to_hazard_m=eff_sight * 0.7,
        cond=cond,
        speed_std_kmh=speed_std_kmh,
        vehicle_class=vehicle_class,
        vru_present=vru_present,
    )
    lat_safe = curve_safe_speed_lateral_kmh(radius_m=radius_m)
    return JSONResponse(
        {
            "condition": condition,
            "effective_sight_m": eff_sight,
            "friction": preset["friction"],
            "speed_kmh": risk.speed_kmh,
            "speed_std_kmh": risk.speed_std_kmh,
            "speed_ucb_kmh": risk.speed_ucb_kmh,
            "vehicle_class": risk.vehicle_class,
            "ssd_m": risk.stopping_distance_m,
            "ssd95_m": risk.stopping_distance_95_m,
            "safe_speed_kmh": min(risk.safe_speed_kmh, lat_safe),
            "lateral_safe_speed_kmh": lat_safe,
            "safety_margin_m": risk.safety_margin_m,
            "risk_score": risk.risk_score,
            "risk_level": risk.risk_level,
            "alert_message": risk.alert_message,
        }
    )
