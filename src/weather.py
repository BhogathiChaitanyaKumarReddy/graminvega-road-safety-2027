"""Lightweight frame-based weather, lighting, and visibility estimator."""

from dataclasses import dataclass
import cv2
import numpy as np


@dataclass
class WeatherState:
    """Estimated ambient visibility and road surface parameters."""
    condition: str          # CLEAR_DAY, NIGHT, NIGHT_GLARE, FOG_RAIN
    mean_luminance: float
    glare_ratio: float
    sharpness: float
    recommended_friction: float
    recommended_reaction_s: float
    effective_sight_m: float


def estimate_weather(frame: np.ndarray, base_sight_m: float = 65.0) -> WeatherState:
    """Estimate lighting/weather condition from a single BGR frame."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean_lum = float(np.mean(gray))
    glare_ratio = float(np.mean(gray > 240))
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast = float(np.std(gray))

    if mean_lum < 65.0:
        if glare_ratio > 0.015:
            return WeatherState(
                condition="NIGHT_GLARE",
                mean_luminance=round(mean_lum, 1),
                glare_ratio=round(glare_ratio, 4),
                sharpness=round(sharpness, 1),
                recommended_friction=0.32,
                recommended_reaction_s=3.0,
                effective_sight_m=round(base_sight_m * 0.72, 1),
            )
        return WeatherState(
            condition="NIGHT",
            mean_luminance=round(mean_lum, 1),
            glare_ratio=round(glare_ratio, 4),
            sharpness=round(sharpness, 1),
            recommended_friction=0.32,
            recommended_reaction_s=2.8,
            effective_sight_m=round(base_sight_m * 0.80, 1),
        )

    if contrast < 36.0 or sharpness < 95.0:
        return WeatherState(
            condition="FOG_RAIN",
            mean_luminance=round(mean_lum, 1),
            glare_ratio=round(glare_ratio, 4),
            sharpness=round(sharpness, 1),
            recommended_friction=0.25,
            recommended_reaction_s=2.8,
            effective_sight_m=round(base_sight_m * 0.65, 1),
        )

    return WeatherState(
        condition="CLEAR_DAY",
        mean_luminance=round(mean_lum, 1),
        glare_ratio=round(glare_ratio, 4),
        sharpness=round(sharpness, 1),
        recommended_friction=0.35,
        recommended_reaction_s=2.5,
        effective_sight_m=round(base_sight_m, 1),
    )
