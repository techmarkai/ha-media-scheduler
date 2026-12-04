"""Single-instance config flow, plus an options step to pick the media folder."""
import os

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import CONF_MEDIA_ROOT, CONF_PLAYERS, CONF_RADIO, DOMAIN, MEDIA_ROOT
from .media import candidate_roots, source_uri_for
from .radio import BY_ID, STATIONS, label


class MediaSchedulerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MediaSchedulerOptionsFlow()

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Media Scheduler", data={})

    async def async_step_import(self, _import_data):
        """Migrate a `media_scheduler:` line in configuration.yaml to an entry."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="Media Scheduler", data={})


class MediaSchedulerOptionsFlow(OptionsFlow):
    """Choose the folder files come from: local disk or a network-storage mount."""

    async def async_step_init(self, user_input=None):
        media_dirs = self.hass.config.media_dirs
        errors = {}
        if user_input is not None:
            root = user_input[CONF_MEDIA_ROOT].strip().rstrip("/") or "/"
            exists = await self.hass.async_add_executor_job(os.path.isdir, root)
            if not exists:
                errors[CONF_MEDIA_ROOT] = "not_a_folder"
            elif source_uri_for(media_dirs, root) is None:
                errors[CONF_MEDIA_ROOT] = "outside_media"
            else:
                return self.async_create_entry(
                    data={CONF_MEDIA_ROOT: root, CONF_PLAYERS: user_input.get(CONF_PLAYERS, []),
                          CONF_RADIO: user_input.get(CONF_RADIO, [])}
                )

        choices = await self.hass.async_add_executor_job(candidate_roots, media_dirs)
        current = self.config_entry.options.get(CONF_MEDIA_ROOT, MEDIA_ROOT)
        players = self.config_entry.options.get(CONF_PLAYERS, [])
        radio = [i for i in self.config_entry.options.get(CONF_RADIO, list(BY_ID)) if i in BY_ID]
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MEDIA_ROOT, default=current): SelectSelector(
                        SelectSelectorConfig(
                            options=choices,
                            custom_value=True,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    ),
                    vol.Optional(CONF_PLAYERS, default=players): EntitySelector(
                        EntitySelectorConfig(domain="media_player", multiple=True)
                    ),
                    vol.Optional(CONF_RADIO, default=radio): SelectSelector(
                        SelectSelectorConfig(
                            options=[{"value": s["id"], "label": f"{label(s)}  ({s['group']})"} for s in STATIONS],
                            multiple=True,
                            mode=SelectSelectorMode.LIST,
                        )
                    ),
                }
            ),
            description_placeholders={"dirs": ", ".join(media_dirs.values())},
            errors=errors,
        )
