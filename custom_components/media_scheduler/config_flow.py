"""Single-instance config flow: no options, just "add the integration"."""
from homeassistant.config_entries import ConfigFlow

from .const import DOMAIN


class MediaSchedulerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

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
