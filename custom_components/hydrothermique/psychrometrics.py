"""Psychrometric helpers — Magnus formula based.

All functions are pure and side-effect free. Inputs are SI: °C and % RH.
"""

from __future__ import annotations

import math

# Magnus-Tetens coefficients (Alduchov & Eskridge 1996 — accurate to ~0.4 % over
# -40..50 °C, which more than covers indoor air).
_MAGNUS_A = 17.625
_MAGNUS_B = 243.04  # °C
_STANDARD_PRESSURE_PA = 101_325.0
_R_DRY_AIR = 287.058  # J/(kg·K)
_R_WATER_VAPOR = 461.495  # J/(kg·K)
_MW_RATIO = _R_DRY_AIR / _R_WATER_VAPOR  # ≈ 0.622


def saturation_vapor_pressure(temperature_c: float) -> float:
    """Saturation vapor pressure of water in air, in Pascals."""
    return 610.94 * math.exp(_MAGNUS_A * temperature_c / (_MAGNUS_B + temperature_c))


def vapor_pressure(temperature_c: float, relative_humidity_pct: float) -> float:
    """Actual partial pressure of water vapor, in Pascals."""
    return saturation_vapor_pressure(temperature_c) * (relative_humidity_pct / 100.0)


def absolute_humidity_g_per_kg(
    temperature_c: float,
    relative_humidity_pct: float,
    pressure_pa: float = _STANDARD_PRESSURE_PA,
) -> float:
    """Specific humidity — grams of water per kg of dry air."""
    pv = vapor_pressure(temperature_c, relative_humidity_pct)
    if pv >= pressure_pa:  # physically impossible but guard against bad inputs
        pv = pressure_pa * 0.9999
    return 1000.0 * _MW_RATIO * pv / (pressure_pa - pv)


def dew_point_c(temperature_c: float, relative_humidity_pct: float) -> float:
    """Dew-point temperature in °C (Magnus inverse)."""
    rh = max(min(relative_humidity_pct, 100.0), 0.001)
    gamma = math.log(rh / 100.0) + _MAGNUS_A * temperature_c / (_MAGNUS_B + temperature_c)
    return _MAGNUS_B * gamma / (_MAGNUS_A - gamma)
