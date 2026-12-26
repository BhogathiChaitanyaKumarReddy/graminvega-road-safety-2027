"""Unit and integration tests for GraminVega."""

from pathlib import Path
import numpy as np
from fastapi.testclient import TestClient

from src.app import app
from src.beacon_hw import HardwareBeaconBridge
from src.physics import (
    RoadConditions,
    assess_vehicle_risk,
    curve_safe_speed_lateral_kmh,
    detect_crash_event,
    safe_speed_for_sight_kmh,
    stopping_sight_distance_m,
)
from src.weather import estimate_weather


def test_irc73_stopping_distance_increases_on_wet_road():
    dry_ssd = stopping_sight_distance_m(80.0, friction=0.35, grade=0.0, reaction_time_s=2.5)
    wet_ssd = stopping_sight_distance_m(80.0, friction=0.25, grade=0.0, reaction_time_s=2.5)
    assert wet_ssd > dry_ssd
    assert dry_ssd > 100.0


def test_safe_speed_for_sight_matches_ssd():
    sight = 65.0
    safe_spd = safe_speed_for_sight_kmh(sight, friction=0.35, grade=-0.02, reaction_time_s=2.5)
    ssd_at_safe = stopping_sight_distance_m(safe_spd, friction=0.35, grade=-0.02, reaction_time_s=2.5)
    assert abs(ssd_at_safe - sight) < 1.0


def test_risk_assessment_triggers_critical_on_speeding():
    cond = RoadConditions(available_sight_m=65.0, friction=0.35, grade=-0.02, reaction_time_s=2.5)
    risk = assess_vehicle_risk(88.0, 45.0, cond)
    assert risk.risk_level == "CRITICAL"
    assert risk.stopping_distance_m > 65.0


def test_weather_estimator_detects_day_and_night():
    day_frame = np.full((360, 640, 3), 160, dtype=np.uint8)
    day_frame[::4, ::4] = 80
    night_frame = np.full((360, 640, 3), 20, dtype=np.uint8)
    assert estimate_weather(day_frame).condition in ("CLEAR_DAY", "FOG_RAIN")
    assert estimate_weather(night_frame).condition == "NIGHT"


def test_api_endpoints_work():
    client = TestClient(app)
    res = client.get("/")
    assert res.status_code == 200
    res_sc = client.get("/api/scenarios")
    assert res_sc.status_code == 200
    assert len(res_sc.json()["scenarios"]) >= 4


def test_hardware_beacon_bridge_commands():
    hw = HardwareBeaconBridge()
    assert hw.send_state("CRITICAL") == "FLASH_RED_12HZ"
    assert hw.send_state("CAUTION") == "PULSE_AMBER"
    assert hw.send_state("SAFE") == "IDLE"


def test_irc73_lateral_curve_and_vru_cap():
    lat_spd = curve_safe_speed_lateral_kmh(radius_m=90.0, superelevation=0.05, lateral_friction=0.15)
    assert 40.0 <= lat_spd <= 55.0
    cond = RoadConditions(available_sight_m=80.0, friction=0.35, grade=0.0, reaction_time_s=2.5)
    risk = assess_vehicle_risk(45.0, 40.0, cond, vru_present=True)
    assert risk.safe_speed_kmh <= 35.0
    assert risk.risk_level == "CRITICAL"


def test_crash_detection_triggers_108_alert():
    evt = detect_crash_event(prev_speed_kmh=78.0, curr_speed_kmh=2.0, dt_s=0.4, pos_m=(2.1, 32.5), vehicle_class="two_wheeler")
    assert evt is not None
    assert evt["event"] == "PROBABLE_CRASH_108_ALERT"
    assert evt["severity_proxy"] == "HIGH"
    assert detect_crash_event(prev_speed_kmh=55.0, curr_speed_kmh=42.0, dt_s=0.4, pos_m=(2.0, 30.0)) is None
