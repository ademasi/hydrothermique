"""Binary-sensor platform: explicit risk flags for automations."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    RH_DRY_MAX,
    ZONE_DRY,
    ZONE_DUST_MITE_RISK,
    ZONE_MOLD_RISK,
    ZONE_UNKNOWN,
)
from .coordinator import HydrothermiqueCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HydrothermiqueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            MoldRiskBinarySensor(coordinator),
            DustMiteRiskBinarySensor(coordinator),
            DrynessRiskBinarySensor(coordinator),
        ]
    )


class _BaseBinarySensor(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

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


class MoldRiskBinarySensor(_BaseBinarySensor):
    _attr_icon = "mdi:mushroom-outline"

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "mold_risk")
        self._attr_name = "Mold risk"

    @property
    def is_on(self) -> bool:
        s = self.coordinator.state
        return s.zone == ZONE_MOLD_RISK and s.mold_risk_sustained


class DustMiteRiskBinarySensor(_BaseBinarySensor):
    _attr_icon = "mdi:bug-outline"

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "dust_mite_risk")
        self._attr_name = "Dust mite risk"

    @property
    def is_on(self) -> bool:
        s = self.coordinator.state
        return s.zone == ZONE_DUST_MITE_RISK and s.dust_mite_risk_sustained


class DrynessRiskBinarySensor(_BaseBinarySensor):
    _attr_icon = "mdi:water-off-outline"

    def __init__(self, coordinator: HydrothermiqueCoordinator) -> None:
        super().__init__(coordinator, "dryness_risk")
        self._attr_name = "Dryness risk"

    @property
    def is_on(self) -> bool:
        s = self.coordinator.state
        if s.zone == ZONE_UNKNOWN or s.relative_humidity_pct is None:
            return False
        return s.relative_humidity_pct < RH_DRY_MAX or s.zone == ZONE_DRY
