"""End-to-end-ish tests for sensor entities."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hydrothermique.const import (
    CONF_HUMIDITY_ENTITY,
    CONF_ROOM_NAME,
    CONF_TEMPERATURE_ENTITY,
    DOMAIN,
    ZONE_COMFORT,
    ZONE_DRY,
    ZONE_UNKNOWN,
)


@pytest.fixture
def configured_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Living room",
        data={
            CONF_ROOM_NAME: "Living room",
            CONF_TEMPERATURE_ENTITY: "sensor.test_temp",
            CONF_HUMIDITY_ENTITY: "sensor.test_humidity",
        },
        unique_id="sensor.test_temp|sensor.test_humidity",
    )


async def test_setup_creates_expected_entities(
    hass: HomeAssistant, configured_entry: MockConfigEntry
):
    hass.states.async_set("sensor.test_temp", "22.0")
    hass.states.async_set("sensor.test_humidity", "50.0")

    configured_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(configured_entry.entry_id)
    await hass.async_block_till_done()

    zone = hass.states.get("sensor.living_room_comfort_zone")
    assert zone is not None
    assert zone.state == ZONE_COMFORT

    abs_hum = hass.states.get("sensor.living_room_absolute_humidity")
    assert abs_hum is not None
    # At 22 °C / 50 % RH the standard psychrometric chart gives ~8.20 g/kg.
    assert float(abs_hum.state) == pytest.approx(8.2, rel=0.05)

    dew = hass.states.get("sensor.living_room_dew_point")
    assert dew is not None
    # Dew point at 22 °C / 50 % RH is ~11.1 °C.
    assert float(dew.state) == pytest.approx(11.1, abs=0.5)


async def test_zone_updates_when_sources_change(
    hass: HomeAssistant, configured_entry: MockConfigEntry
):
    hass.states.async_set("sensor.test_temp", "22.0")
    hass.states.async_set("sensor.test_humidity", "50.0")

    configured_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(configured_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.living_room_comfort_zone").state == ZONE_COMFORT

    # Drop the humidity well into the dry zone.
    hass.states.async_set("sensor.test_humidity", "20.0")
    await hass.async_block_till_done()

    assert hass.states.get("sensor.living_room_comfort_zone").state == ZONE_DRY


async def test_unknown_when_sources_unavailable(
    hass: HomeAssistant, configured_entry: MockConfigEntry
):
    hass.states.async_set("sensor.test_temp", "unavailable")
    hass.states.async_set("sensor.test_humidity", "unavailable")

    configured_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(configured_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.living_room_comfort_zone").state == ZONE_UNKNOWN


async def test_dryness_binary_sensor_trips_below_threshold(
    hass: HomeAssistant, configured_entry: MockConfigEntry
):
    hass.states.async_set("sensor.test_temp", "22.0")
    hass.states.async_set("sensor.test_humidity", "20.0")

    configured_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(configured_entry.entry_id)
    await hass.async_block_till_done()

    dryness = hass.states.get("binary_sensor.living_room_dryness_risk")
    assert dryness is not None
    assert dryness.state == "on"


async def test_unload_removes_entities(
    hass: HomeAssistant, configured_entry: MockConfigEntry
):
    hass.states.async_set("sensor.test_temp", "22.0")
    hass.states.async_set("sensor.test_humidity", "50.0")

    configured_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(configured_entry.entry_id)
    await hass.async_block_till_done()

    assert await hass.config_entries.async_unload(configured_entry.entry_id)
    await hass.async_block_till_done()
    # After unload, HA keeps entities registered but marks state as unavailable.
    state = hass.states.get("sensor.living_room_comfort_zone")
    assert state is None or state.state == "unavailable"
