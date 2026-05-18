"""Sensor platform: zone label + derived psychrometric values."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import ALL_ZONES, DOMAIN, ZONE_ADVICE
from .coordinator import HydrothermiqueCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HydrothermiqueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ZoneSensor(coordinator),
            AbsoluteHumiditySensor(coordinator),
            DewPointSensor(coordinator),
        ]
    )


class _BaseEntity(SensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: HydrothermiqueCoordinator, suffix: str) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=coordinator.room_name,
            manufacturer="Hydrothermique",
            model="Hygrothermal comfort advisor",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()


class ZoneSensor(_BaseEntity):
    _attr_translation_key = "zone"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(ALL_ZONES)
    _attr_icon = "mdi:home-thermometer-outline"

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "zone")
        self._attr_name = "Comfort zone"

    @property
    def native_value(self) -> str:
        return self.coordinator.state.zone

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        s = self.coordinator.state
        return {
            "advice": ZONE_ADVICE.get(s.zone, ""),
            "temperature_c": s.temperature_c,
            "relative_humidity_pct": s.relative_humidity_pct,
            "absolute_humidity_g_kg": s.absolute_humidity_g_kg,
            "dew_point_c": s.dew_point_c,
            "mold_risk_sustained": s.mold_risk_sustained,
            "dust_mite_risk_sustained": s.dust_mite_risk_sustained,
            "last_updated": s.last_updated.isoformat(),
        }


class AbsoluteHumiditySensor(_BaseEntity):
    _attr_native_unit_of_measurement = "g/kg"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:water-percent"
    _attr_suggested_display_precision = 2
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "absolute_humidity")
        self._attr_name = "Absolute humidity"

    @property
    def native_value(self) -> float | None:
        return self.coordinator.state.absolute_humidity_g_kg


class DewPointSensor(_BaseEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = "°C"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "dew_point")
        self._attr_name = "Dew point"

    @property
    def native_value(self) -> float | None:
        return self.coordinator.state.dew_point_c
