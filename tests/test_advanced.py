"""Unit tests for Domain 1-10 software modules in src/advanced_its.py."""

import numpy as np
from src.advanced_its import (
    blur_privacy_regions,
    compute_head_on_ttc,
    cost_benefit_summary,
    encode_lorawan_packet,
    estimate_dcp_visibility_m,
    fatigue_and_hydroplane_adjust,
    forensic_crash_hash,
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
