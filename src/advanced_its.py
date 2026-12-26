"""Advanced ITS modules from the 500-item engineering roadmap (Domains 1-9 software core)."""

import hashlib
import json
import math
import struct
from typing import Dict, List, Tuple
import cv2
import numpy as np


def estimate_dcp_visibility_m(frame: np.ndarray, max_vis_m: float = 150.0) -> float:
    """Domain 1 (#6): Estimate meteorological visibility (m) via Dark Channel Prior haze proxy."""
    if frame is None or frame.size == 0:
        return 15.0
    dark = np.min(frame, axis=2)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 11))
    dark_eroded = cv2.erode(dark, kernel)
    mean_dark = float(np.mean(dark_eroded)) / 255.0
    # Higher dark-channel floor indicates denser atmospheric scattering/fog
    vis = max(12.0, min(max_vis_m, max_vis_m * (1.0 - 0.85 * mean_dark)))
    return round(vis, 1)


def blur_privacy_regions(frame: np.ndarray, boxes: List[Tuple[int, int, int, int]]) -> np.ndarray:
    """Domain 1 (#31): On-device DPDP privacy blur on lower-bumper plate & upper-cabin face zones."""
    out = frame.copy()
    h_img, w_img = out.shape[:2]
    for x, y, bw, bh in boxes:
        if bw < 16 or bh < 16:
            continue
        # Blur windshield/cabin + lower bumper plate strip
        for ry1, ry2 in [(y, y + int(bh * 0.4)), (y + int(bh * 0.68), y + bh)]:
            x1, x2 = max(0, x), min(w_img, x + bw)
            y1, y2 = max(0, ry1), min(h_img, ry2)
            if x2 > x1 + 4 and y2 > y1 + 4:
                out[y1:y2, x1:x2] = cv2.GaussianBlur(out[y1:y2, x1:x2], (15, 15), 0)
    return out


def compute_head_on_ttc(
    pos1_m: Tuple[float, float],
    vel1_mps: Tuple[float, float],
    pos2_m: Tuple[float, float],
    vel2_mps: Tuple[float, float],
) -> float | None:
    """Domain 2 (#78): Multi-target Time-to-Collision (s) between two approaching vehicles."""
    dx = pos2_m[0] - pos1_m[0]
    dy = pos2_m[1] - pos1_m[1]
    dvx = vel1_mps[0] - vel2_mps[0]
    dvy = vel1_mps[1] - vel2_mps[1]
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return 0.0
    closing = (dx * dvx + dy * dvy) / dist
    if closing <= 0.2:
        return None
    return round(dist / closing, 2)


def fatigue_and_hydroplane_adjust(
    hour_ist: int,
    tire_pressure_psi: float = 32.0,
    base_reaction_s: float = 2.5,
) -> Dict[str, float]:
    """Domain 3 (#105, #112): Night-fatigue reaction penalty & wet hydroplaning threshold."""
    is_fatigue_window = hour_ist >= 23 or hour_ist < 5
    reaction_s = round(base_reaction_s + (0.8 if is_fatigue_window else 0.0), 2)
    hydroplane_kmh = round(64.0 * math.sqrt(max(15.0, tire_pressure_psi) / 14.5) * 0.85, 1)
    return {"reaction_time_s": reaction_s, "hydroplane_kmh": hydroplane_kmh}


def encode_lorawan_packet(
    node_id: int,
    speed_kmh: float,
    ssd95_m: float,
    risk_level: str,
) -> bytes:
    """Domain 6 (#260): Compact 8-byte binary LoRaWAN payload for 865 MHz India ISM band."""
    lvl_map = {"SAFE": 0, "CAUTION": 1, "CRITICAL": 2}
    spd_x10 = max(0, min(65535, int(round(speed_kmh * 10))))
    ssd_x10 = max(0, min(65535, int(round(ssd95_m * 10))))
    lvl = lvl_map.get(risk_level, 0)
    return struct.pack(">HHHBx", node_id & 0xFFFF, spd_x10, ssd_x10, lvl)


def forensic_crash_hash(payload: dict) -> str:
    """Domain 7 (#337): Tamper-evident SHA-256 digest for iRAD/e-DAR crash telemetry."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def cost_benefit_summary(nodes_deployed: int = 100, node_cost_inr: int = 4200, radar_cost_inr: int = 800000) -> Dict[str, float]:
    """Domain 10 (#471): Capital efficiency & gantry-equivalent coverage ratio."""
    total_cost = nodes_deployed * node_cost_inr
    gantries_equiv = round(total_cost / max(1, radar_cost_inr), 2)
    return {
        "nodes_deployed": nodes_deployed,
        "total_cost_inr": total_cost,
        "radar_gantries_equivalent": gantries_equiv,
        "cost_ratio": round(radar_cost_inr / max(1, node_cost_inr), 1),
    }
