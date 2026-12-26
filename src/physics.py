"""IRC:73 / IRC:SP:84 Stopping Sight Distance, uncertainty propagation (SSD95), and class-aware physics."""

from dataclasses import dataclass
import math


VEHICLE_PHYSICS = {
    "two_wheeler": {"friction_scale": 0.90, "reaction_bonus_s": 0.0, "risk_weight": 1.20},
    "car": {"friction_scale": 1.00, "reaction_bonus_s": 0.0, "risk_weight": 1.00},
    "heavy_vehicle": {"friction_scale": 0.80, "reaction_bonus_s": 0.3, "risk_weight": 1.35},
}


@dataclass
class RoadConditions:
    """Physical road and driver parameters for Stopping Sight Distance."""
    available_sight_m: float = 65.0
    friction: float = 0.35
    grade: float = -0.02
    reaction_time_s: float = 2.5
    gravity: float = 9.81


@dataclass
class RiskAssessment:
    """Computed stopping distance, 95% UCB fail-safe SSD, safety margin, and alert level."""
    speed_kmh: float
    speed_std_kmh: float
    speed_ucb_kmh: float
    vehicle_class: str
    stopping_distance_m: float
    stopping_distance_95_m: float
    available_sight_m: float
    safety_margin_m: float
    safe_speed_kmh: float
    ttc_s: float
    risk_score: float
    risk_level: str  # SAFE, CAUTION, CRITICAL
    alert_message: str


def stopping_sight_distance_m(
    speed_kmh: float,
    friction: float = 0.35,
    grade: float = 0.0,
    reaction_time_s: float = 2.5,
    gravity: float = 9.81,
) -> float:
    """Compute IRC:73 Stopping Sight Distance (SSD) in meters.

    SSD = v * t_r + v^2 / (2 * g * (f + G))
    """
    if speed_kmh <= 0:
        return 0.0
    v = speed_kmh / 3.6
    effective_f = max(0.08, friction + grade)
    lag_dist = v * reaction_time_s
    braking_dist = (v * v) / (2.0 * gravity * effective_f)
    return round(lag_dist + braking_dist, 2)


def safe_speed_for_sight_kmh(
    available_sight_m: float,
    friction: float = 0.35,
    grade: float = 0.0,
    reaction_time_s: float = 2.5,
    gravity: float = 9.81,
) -> float:
    """Solve quadratic SSD(v) = available_sight_m for maximum safe speed in km/h."""
    if available_sight_m <= 1.0:
        return 10.0
    effective_f = max(0.08, friction + grade)
    a = 1.0 / (2.0 * gravity * effective_f)
    b = reaction_time_s
    c = -available_sight_m
    discriminant = b * b - 4.0 * a * c
    v_mps = (-b + math.sqrt(max(0.0, discriminant))) / (2.0 * a)
    return round(v_mps * 3.6, 1)


def assess_vehicle_risk(
    speed_kmh: float,
    distance_to_hazard_m: float,
    cond: RoadConditions,
    speed_std_kmh: float = 0.0,
    vehicle_class: str = "car",
    vru_present: bool = False,
) -> RiskAssessment:
    """Evaluate crash risk using fail-safe 95% UCB speed, VRU cap, and class-specific braking physics."""
    vp = VEHICLE_PHYSICS.get(vehicle_class, VEHICLE_PHYSICS["car"])
    eff_friction = cond.friction * vp["friction_scale"]
    eff_reaction = cond.reaction_time_s + vp["reaction_bonus_s"]

    speed_ucb = speed_kmh + 1.96 * max(0.0, speed_std_kmh)
    ssd = stopping_sight_distance_m(speed_kmh, eff_friction, cond.grade, eff_reaction, cond.gravity)
    ssd_95 = stopping_sight_distance_m(speed_ucb, eff_friction, cond.grade, eff_reaction, cond.gravity)
    safe_spd = safe_speed_for_sight_kmh(cond.available_sight_m, eff_friction, cond.grade, eff_reaction, cond.gravity)
    if vru_present:
        safe_spd = min(safe_spd, 35.0)

    v_mps = max(0.5, speed_kmh / 3.6)
    ttc = round(max(0.0, distance_to_hazard_m) / v_mps, 2)
    margin = round(cond.available_sight_m - ssd_95, 2)

    ratio_95 = ssd_95 / max(1.0, cond.available_sight_m)
    raw_score = min(1.0, max(0.0, (ratio_95 - 0.45) / 0.75) * vp["risk_weight"] * (1.25 if vru_present else 1.0))

    if ratio_95 >= 1.0 or speed_kmh > safe_spd + 5.0:
        level = "CRITICAL"
        vru_tag = " + VRU AHEAD" if vru_present else ""
        msg = (
            f"SLOW DOWN [{vehicle_class.upper()}{vru_tag}]! {speed_kmh:.0f}+/-{speed_std_kmh:.0f} km/h "
            f"(SSD95 {ssd_95:.0f}m > Sight {cond.available_sight_m:.0f}m)"
        )
    elif ratio_95 >= 0.78 or speed_kmh > safe_spd - 5.0:
        level = "CAUTION"
        msg = f"CAUTION [{vehicle_class.upper()}]: Reduce below {safe_spd:.0f} km/h (Margin {margin:.0f}m)"
    else:
        level = "SAFE"
        msg = f"Safe margin +{margin:.0f}m within stopping sight distance"

    return RiskAssessment(
        speed_kmh=round(speed_kmh, 1),
        speed_std_kmh=round(speed_std_kmh, 1),
        speed_ucb_kmh=round(speed_ucb, 1),
        vehicle_class=vehicle_class,
        stopping_distance_m=ssd,
        stopping_distance_95_m=ssd_95,
        available_sight_m=cond.available_sight_m,
        safety_margin_m=margin,
        safe_speed_kmh=safe_spd,
        ttc_s=ttc,
        risk_score=round(raw_score, 3),
        risk_level=level,
        alert_message=msg,
    )


def curve_safe_speed_lateral_kmh(
    radius_m: float,
    superelevation: float = 0.05,
    lateral_friction: float = 0.15,
    gravity: float = 9.81,
) -> float:
    """IRC:73 horizontal curve rollover/skid speed limit: v = sqrt(g * R * (e + f_lat))."""
    if radius_m <= 5.0:
        return 15.0
    v_mps = math.sqrt(gravity * radius_m * max(0.05, superelevation + lateral_friction))
    return round(v_mps * 3.6, 1)


def detect_crash_event(
    prev_speed_kmh: float,
    curr_speed_kmh: float,
    dt_s: float,
    pos_m: tuple[float, float],
    vehicle_class: str = "car",
) -> dict | None:
    """Detect probable impact via abrupt deceleration spike (>25 km/h drop in <0.6s) for 108 dispatch."""
    if dt_s <= 0.0 or dt_s > 0.65:
        return None
    drop = prev_speed_kmh - curr_speed_kmh
    if drop >= 25.0 and curr_speed_kmh <= 8.0:
        return {
            "event": "PROBABLE_CRASH_108_ALERT",
            "delta_v_kmh": round(drop, 1),
            "vehicle_class": vehicle_class,
            "pos_m": [round(pos_m[0], 2), round(pos_m[1], 2)],
            "severity_proxy": "HIGH" if vehicle_class in ("two_wheeler", "heavy_vehicle") or drop >= 45.0 else "MODERATE",
        }
    return None
