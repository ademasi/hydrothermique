"""Hygrothermal comfort zone classifier.

Pure decision function — no side effects, no HA imports — so it stays trivially
testable. The `sustained_*` flags are produced by the coordinator using a
rolling-window accumulator and passed in here.
"""

from __future__ import annotations

from dataclasses import dataclass

from .const import (
    RH_COMFORT_MAX,
    RH_COMFORT_MIN,
    RH_DRY_MAX,
    RH_MITE_MIN,
    RH_MOLD_MIN,
    T_COLD_MAX,
    T_COMFORT_MAX,
    T_COMFORT_MIN,
    T_HOT_MIN,
    T_MITE_MAX,
    T_MITE_MIN,
    ZONE_BORDERLINE,
    ZONE_COLD,
    ZONE_COMFORT,
    ZONE_DRY,
    ZONE_DUST_MITE_RISK,
    ZONE_HOT,
    ZONE_MOLD_RISK,
)


@dataclass(frozen=True)
class ZoneInputs:
    temperature_c: float
    relative_humidity_pct: float
    # Optional sustained-window flags. If None, treated as "do not require sustain".
    high_rh_sustained: bool | None = None
    mite_conditions_sustained: bool | None = None


def classify_zone(inputs: ZoneInputs) -> str:
    """Return the dominant zone identifier for the given (T, RH).

    Priority order, matching the source chart:
        cold/hot > dry > mold_risk > dust_mite_risk > comfort > borderline
    """
    t = inputs.temperature_c
    rh = inputs.relative_humidity_pct

    if t < T_COLD_MAX:
        return ZONE_COLD
    if t > T_HOT_MIN:
        return ZONE_HOT
    if rh < RH_DRY_MAX:
        return ZONE_DRY
    if rh > RH_MOLD_MIN and (inputs.high_rh_sustained is not False):
        return ZONE_MOLD_RISK
    if (
        rh > RH_MITE_MIN
        and T_MITE_MIN <= t <= T_MITE_MAX
        and (inputs.mite_conditions_sustained is not False)
    ):
        return ZONE_DUST_MITE_RISK
    if RH_COMFORT_MIN <= rh <= RH_COMFORT_MAX and T_COMFORT_MIN <= t <= T_COMFORT_MAX:
        return ZONE_COMFORT
    return ZONE_BORDERLINE
