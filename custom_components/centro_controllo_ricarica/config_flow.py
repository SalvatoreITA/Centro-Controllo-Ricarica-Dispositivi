"""Config flow: una voce per ogni dispositivo da ricaricare."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.util import slugify

from .const import CONF_BATTERY, CONF_NAME, CONF_SWITCH, DOMAIN


def _schema(current: dict[str, Any], with_name: bool) -> vol.Schema:
    fields: dict = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=current.get(CONF_NAME, ""))] = (
            selector.TextSelector()
        )
    fields[vol.Required(CONF_BATTERY, default=current.get(CONF_BATTERY, vol.UNDEFINED))] = (
        selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor"))
    )
    fields[vol.Required(CONF_SWITCH, default=current.get(CONF_SWITCH, vol.UNDEFINED))] = (
        selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["switch", "input_boolean", "light"])
        )
    )
    return vol.Schema(fields)


class RicaricaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Aggiunge un dispositivo."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if not name:
                errors[CONF_NAME] = "nome_vuoto"
            elif user_input[CONF_BATTERY] == user_input[CONF_SWITCH]:
                errors["base"] = "stessa_entita"
            else:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                user_input[CONF_NAME] = name
                return self.async_create_entry(title=name, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}, with_name=True),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> RicaricaOptionsFlow:
        return RicaricaOptionsFlow(config_entry)


class RicaricaOptionsFlow(config_entries.OptionsFlow):
    """Cambia sensore batteria / switch di un dispositivo esistente."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_BATTERY] == user_input[CONF_SWITCH]:
                errors["base"] = "stessa_entita"
            else:
                return self.async_create_entry(title="", data=user_input)

        current = {**self._entry.data, **self._entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(user_input or current, with_name=False),
            errors=errors,
        )
