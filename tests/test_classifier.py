"""Tests for the zone classifier."""

from __future__ import annotations

import pytest

from custom_components.hydrothermique.classifier import ZoneInputs, classify_zone
from custom_components.hydrothermique.const import (
    ZONE_BORDERLINE,
    ZONE_COLD,
    ZONE_COMFORT,
    ZONE_DRY,
    ZONE_DUST_MITE_RISK,
    ZONE_HOT,
    ZONE_MOLD_RISK,
)


@pytest.mark.parametrize(
    ("t", "rh", "expected"),
    [
        # Center of the comfort polygon.
        (22.0, 50.0, ZONE_COMFORT),
        (21.0, 45.0, ZONE_COMFORT),
        # Below thermal envelope.
        (15.0, 50.0, ZONE_COLD),
        # Above thermal envelope.
        (30.0, 50.0, ZONE_HOT),
        # Dryness — low RH overrides comfort RH range.
        (22.0, 20.0, ZONE_DRY),
        # Borderline — inside thermal envelope, RH between dry and risk thresholds.
        (22.0, 35.0, ZONE_BORDERLINE),
    ],
)
def test_classify_basic_zones(t, rh, expected):
    assert classify_zone(ZoneInputs(temperature_c=t, relative_humidity_pct=rh)) == expected


def test_mold_risk_requires_sustained_condition():
    # Condition is met but not sustained → not yet mold_risk.
    not_yet = ZoneInputs(temperature_c=23.0, relative_humidity_pct=75.0, high_rh_sustained=False)
    # Borderline because the high-RH check is short-circuited by False.
    assert classify_zone(not_yet) != ZONE_MOLD_RISK

    sustained = ZoneInputs(
        temperature_c=23.0, relative_humidity_pct=75.0, high_rh_sustained=True
    )
    assert classify_zone(sustained) == ZONE_MOLD_RISK


def test_dust_mite_risk_requires_warm_room_and_humidity():
    # Cool room — no dust-mite risk even at 60 % RH.
    cool = ZoneInputs(temperature_c=19.0, relative_humidity_pct=60.0)
    assert classify_zone(cool) != ZONE_DUST_MITE_RISK

    # Warm and humid — dust mite zone.
    warm = ZoneInputs(
        temperature_c=23.0,
        relative_humidity_pct=60.0,
        mite_conditions_sustained=True,
    )
    assert classify_zone(warm) == ZONE_DUST_MITE_RISK


def test_mold_risk_priority_over_mite_risk():
    # Very high RH in the dust-mite temperature range → mold takes precedence.
    inputs = ZoneInputs(
        temperature_c=23.0,
        relative_humidity_pct=80.0,
        high_rh_sustained=True,
        mite_conditions_sustained=True,
    )
    assert classify_zone(inputs) == ZONE_MOLD_RISK


def test_dryness_priority_over_comfort():
    # RH below the dryness threshold even with comfortable temperature.
    inputs = ZoneInputs(temperature_c=22.0, relative_humidity_pct=25.0)
    assert classify_zone(inputs) == ZONE_DRY


def test_cold_overrides_humidity_zones():
    inputs = ZoneInputs(temperature_c=10.0, relative_humidity_pct=80.0, high_rh_sustained=True)
    assert classify_zone(inputs) == ZONE_COLD
