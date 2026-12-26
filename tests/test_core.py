"""Unit and integration tests for GraminVega."""

from pathlib import Path
import numpy as np
from fastapi.testclient import TestClient

from src.app import app
from src.beacon_hw import HardwareBeaconBridge
from src.physics import RoadConditions, assess_vehicle_risk, safe_speed_for_sight_kmh, stopping_sight_distance_m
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
