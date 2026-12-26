"""Unit tests for Domain 1-10 software modules in src/advanced_its.py."""

import numpy as np
from src.advanced_its import (
    blur_privacy_regions,
    build_irad_crash_record,
    compute_head_on_ttc,
    cost_benefit_summary,
    detect_brake_lights,
    detect_wrong_way,
    encode_lorawan_packet,
    estimate_curve_radius_and_grade,
    estimate_dcp_visibility_m,
    fatigue_and_hydroplane_adjust,
    forensic_crash_hash,
    rear_end_shockwave_risk,
)


def test_dcp_visibility_drops_in_dense_fog():
    clear = np.full((120, 160, 3), 25, dtype=np.uint8)
    fog = np.full((120, 160, 3), 215, dtype=np.uint8)
    assert estimate_dcp_visibility_m(clear) > estimate_dcp_visibility_m(fog)


def test_privacy_blur_preserves_shape():
    frame = np.random.randint(0, 255, (180, 320, 3), dtype=np.uint8)
    blurred = blur_privacy_regions(frame, [(40, 40, 80, 60)])
    assert blurred.shape == frame.shape
    assert not np.array_equal(blurred, frame)


def test_head_on_ttc_and_fatigue():
    ttc = compute_head_on_ttc((2.0, 10.0), (0.0, 20.0), (2.0, 70.0), (0.0, -10.0))
    assert ttc == 2.0
    assert compute_head_on_ttc((2.0, 10.0), (0.0, 10.0), (2.0, 70.0), (0.0, 20.0)) is None
    adj = fatigue_and_hydroplane_adjust(hour_ist=2, tire_pressure_psi=32.0)
    assert adj["reaction_time_s"] == 3.3


def test_lorawan_packet_forensic_hash_and_cba():
    pkt = encode_lorawan_packet(node_id=42, speed_kmh=88.5, ssd95_m=154.2, risk_level="CRITICAL")
    assert len(pkt) == 8
    h1 = forensic_crash_hash({"node": 42, "speed": 88.5})
    h2 = forensic_crash_hash({"speed": 88.5, "node": 42})
    assert h1 == h2 and len(h1) == 64
    cba = cost_benefit_summary(190)
    assert cba["cost_ratio"] > 180.0


def test_wrong_way_brake_lights_shockwave_and_irad():
    assert detect_wrong_way((0.0, 15.0), expected_dir=(0.0, -1.0)) is True
    assert detect_wrong_way((0.0, -15.0), expected_dir=(0.0, -1.0)) is False
    red_roi = np.full((30, 60, 3), (0, 0, 255), dtype=np.uint8)
    assert detect_brake_lights(red_roi) > 0.9
    sw = rear_end_shockwave_risk(lead_speed_kmh=26.0, follow_speed_kmh=80.0, gap_m=22.0)
    assert sw["risk"] == "CRITICAL"
    gis = estimate_curve_radius_and_grade((20.8000, 85.1000, 110.0), (20.8005, 85.1005, 108.0), (20.8008, 85.1012, 106.0))
    assert gis["radius_m"] > 10.0 and gis["grade"] < 0.0
    irad = build_irad_crash_record("NH55-KM42", 48.0, "two_wheeler", 20.8005, 85.1005)
    assert irad["severity"] == "FATAL_HIGH_RISK" and len(irad["sha256"]) == 64
