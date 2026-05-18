"""Constants for the Hydrothermique integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "hydrothermique"

CONF_ROOM_NAME: Final = "room_name"
CONF_TEMPERATURE_ENTITY: Final = "temperature_entity"
CONF_HUMIDITY_ENTITY: Final = "humidity_entity"

# Zone identifiers (also used as translation keys and sensor states)
ZONE_COMFORT: Final = "comfort"
ZONE_DRY: Final = "dry"
ZONE_MOLD_RISK: Final = "mold_risk"
ZONE_DUST_MITE_RISK: Final = "dust_mite_risk"
ZONE_COLD: Final = "cold"
ZONE_HOT: Final = "hot"
ZONE_BORDERLINE: Final = "borderline"
ZONE_UNKNOWN: Final = "unknown"

ALL_ZONES: Final = (
    ZONE_COMFORT,
    ZONE_DRY,
    ZONE_MOLD_RISK,
    ZONE_DUST_MITE_RISK,
    ZONE_COLD,
    ZONE_HOT,
    ZONE_BORDERLINE,
    ZONE_UNKNOWN,
)

# Thresholds (derived from ASHRAE 55 / EPA / IAQ literature; see README).
T_COLD_MAX: Final = 17.0  # °C, below → cold
T_HOT_MIN: Final = 27.0  # °C, above → hot
RH_DRY_MAX: Final = 30.0  # %, below → dryness risk
RH_MOLD_MIN: Final = 70.0  # %, above → mold/fungi risk
RH_MITE_MIN: Final = 50.0  # %, above (with right T) → dust-mite risk
T_MITE_MIN: Final = 20.0
T_MITE_MAX: Final = 25.0
RH_COMFORT_MIN: Final = 40.0
RH_COMFORT_MAX: Final = 60.0
T_COMFORT_MIN: Final = 19.0
T_COMFORT_MAX: Final = 25.0

# Recommendations surfaced as sensor attributes.
ZONE_ADVICE: Final[dict[str, str]] = {
    ZONE_COMFORT: "Conditions are within the hygrothermal comfort zone.",
    ZONE_DRY: (
        "Air is too dry. Consider a humidifier, more indoor plants, or "
        "lower the heating set-point to reduce dryness."
    ),
    ZONE_MOLD_RISK: (
        "Humidity is high enough to encourage mould and micro-fungi. "
        "Ventilate, run a dehumidifier, and check for condensation on cold walls."
    ),
    ZONE_DUST_MITE_RISK: (
        "Conditions favour dust mites. Keep RH below 50%, wash bedding at ≥60°C, "
        "and ventilate to reduce humidity."
    ),
    ZONE_COLD: "Air temperature is below the comfort range.",
    ZONE_HOT: "Air temperature is above the comfort range.",
    ZONE_BORDERLINE: "Conditions are outside the target comfort polygon but not at risk.",
    ZONE_UNKNOWN: "Source sensors are unavailable.",
}
