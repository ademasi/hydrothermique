"""Config flow — onboarding the user one room at a time.

Each config entry represents a single room with one temperature entity and one
humidity entity. Adding a new room is done by re-running the integration's
"Add" button in the HA UI, which spawns another config flow.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import Platform
from homeassistant.helpers import selector

from .const import (
    CONF_HUMIDITY_ENTITY,
    CONF_ROOM_NAME,
    CONF_TEMPERATURE_ENTITY,
    DOMAIN,
)


def _build_schema() -> vol.Schema:
    """Schema with entity selectors filtered by device_class."""
    return vol.Schema(
        {
            vol.Required(CONF_ROOM_NAME): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
            ),
            vol.Required(CONF_TEMPERATURE_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=Platform.SENSOR,
                    device_class="temperature",
                )
            ),
            vol.Required(CONF_HUMIDITY_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=Platform.SENSOR,
                    device_class="humidity",
                )
            ),
        }
    )


class HydrothermiqueConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            room_name: str = user_input[CONF_ROOM_NAME].strip()
            temp_entity: str = user_input[CONF_TEMPERATURE_ENTITY]
            hum_entity: str = user_input[CONF_HUMIDITY_ENTITY]

            if not room_name:
                errors[CONF_ROOM_NAME] = "room_name_required"
            elif temp_entity == hum_entity:
                errors["base"] = "same_entity"
            else:
                unique_id = f"{temp_entity}|{hum_entity}"
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=room_name,
                    data={
                        CONF_ROOM_NAME: room_name,
                        CONF_TEMPERATURE_ENTITY: temp_entity,
                        CONF_HUMIDITY_ENTITY: hum_entity,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(),
            errors=errors,
        )
