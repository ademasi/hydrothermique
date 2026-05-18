"""Tests for the psychrometric helpers."""

from __future__ import annotations

import math

import pytest

from custom_components.hydrothermique.psychrometrics import (
    absolute_humidity_g_per_kg,
    dew_point_c,
    saturation_vapor_pressure,
    vapor_pressure,
)


def test_saturation_vapor_pressure_at_zero():
    # ~611 Pa at 0 °C (textbook value).
    assert saturation_vapor_pressure(0.0) == pytest.approx(611, rel=0.01)


def test_saturation_vapor_pressure_at_twenty():
    # ~2339 Pa at 20 °C (CRC handbook).
    assert saturation_vapor_pressure(20.0) == pytest.approx(2339, rel=0.02)


def test_vapor_pressure_scales_with_rh():
    psat = saturation_vapor_pressure(20.0)
    assert vapor_pressure(20.0, 50.0) == pytest.approx(psat * 0.5)
    assert vapor_pressure(20.0, 100.0) == pytest.approx(psat)


@pytest.mark.parametrize(
    ("temperature_c", "rh_pct", "expected_g_kg"),
    [
        # Reference values cross-checked against standard psychrometric charts.
        (20.0, 50.0, 7.26),
        (22.0, 60.0, 9.97),
        (25.0, 40.0, 7.94),
        (18.0, 70.0, 9.04),
    ],
)
def test_absolute_humidity_matches_chart(temperature_c, rh_pct, expected_g_kg):
    actual = absolute_humidity_g_per_kg(temperature_c, rh_pct)
    assert actual == pytest.approx(expected_g_kg, rel=0.03)


def test_dew_point_equals_air_temp_at_100_pct():
    assert dew_point_c(20.0, 100.0) == pytest.approx(20.0, abs=0.05)


@pytest.mark.parametrize(
    ("temperature_c", "rh_pct", "expected_dp"),
    [
        (20.0, 50.0, 9.3),
        (25.0, 60.0, 16.7),
        (15.0, 80.0, 11.5),
    ],
)
def test_dew_point_matches_chart(temperature_c, rh_pct, expected_dp):
    actual = dew_point_c(temperature_c, rh_pct)
    assert actual == pytest.approx(expected_dp, abs=0.5)


def test_dew_point_handles_clamped_rh():
    # RH=0 would blow up the log; the function clamps to a tiny positive number.
    result = dew_point_c(20.0, 0.0)
    assert math.isfinite(result)
    assert result < -20.0
