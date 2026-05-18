"""Tests for the config flow — onboarding one room at a time."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.hydrothermique.const import (
    CONF_HUMIDITY_ENTITY,
    CONF_ROOM_NAME,
    CONF_TEMPERATURE_ENTITY,
    DOMAIN,
)


async def test_user_flow_creates_entry(hass: HomeAssistant):
    """Happy path: user names the room and picks two distinct sensors."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "Living room",
            CONF_TEMPERATURE_ENTITY: "sensor.living_temp",
            CONF_HUMIDITY_ENTITY: "sensor.living_humidity",
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == "Living room"
    assert result["data"] == {
        CONF_ROOM_NAME: "Living room",
        CONF_TEMPERATURE_ENTITY: "sensor.living_temp",
        CONF_HUMIDITY_ENTITY: "sensor.living_humidity",
    }


async def test_same_entity_rejected(hass: HomeAssistant):
    """Picking the same entity for temperature and humidity should error."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: "Bedroom",
            CONF_TEMPERATURE_ENTITY: "sensor.combined",
            CONF_HUMIDITY_ENTITY: "sensor.combined",
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "same_entity"}


async def test_duplicate_sensor_pair_aborts(hass: HomeAssistant):
    """Re-adding the same sensor pair should abort with already_configured."""
    payload = {
        CONF_ROOM_NAME: "Kitchen",
        CONF_TEMPERATURE_ENTITY: "sensor.kitchen_temp",
        CONF_HUMIDITY_ENTITY: "sensor.kitchen_humidity",
    }

    first = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    first = await hass.config_entries.flow.async_configure(first["flow_id"], payload)
    assert first["type"] == FlowResultType.CREATE_ENTRY

    second = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    second = await hass.config_entries.flow.async_configure(second["flow_id"], payload)
    assert second["type"] == FlowResultType.ABORT
    assert second["reason"] == "already_configured"


async def test_multiple_rooms_can_coexist(hass: HomeAssistant):
    """Two different sensor pairs should both create entries (per-room support)."""
    living = {
        CONF_ROOM_NAME: "Living room",
        CONF_TEMPERATURE_ENTITY: "sensor.living_temp",
        CONF_HUMIDITY_ENTITY: "sensor.living_humidity",
    }
    bedroom = {
        CONF_ROOM_NAME: "Bedroom",
        CONF_TEMPERATURE_ENTITY: "sensor.bedroom_temp",
        CONF_HUMIDITY_ENTITY: "sensor.bedroom_humidity",
    }

    for payload in (living, bedroom):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], payload)
        assert result["type"] == FlowResultType.CREATE_ENTRY

    entries = hass.config_entries.async_entries(DOMAIN)
    titles = {e.title for e in entries}
    assert titles == {"Living room", "Bedroom"}


@pytest.mark.parametrize("blank", ["", "   "])
async def test_empty_room_name_rejected(hass: HomeAssistant, blank: str):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            CONF_ROOM_NAME: blank,
            CONF_TEMPERATURE_ENTITY: "sensor.t",
            CONF_HUMIDITY_ENTITY: "sensor.h",
        },
    )
    assert result["type"] == FlowResultType.FORM
    assert "room_name" in result["errors"]
