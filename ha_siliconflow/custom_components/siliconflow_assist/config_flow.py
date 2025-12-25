from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_CHAT_MODEL,
    CONF_STT_MODEL,
    CONF_TTS_FORMAT,
    CONF_TTS_MODEL,
    CONF_TTS_VOICE,
    DEFAULT_BASE_URL,
    DEFAULT_CHAT_MODEL,
    DEFAULT_STT_MODEL,
    DEFAULT_TTS_FORMAT,
    DEFAULT_TTS_MODEL,
    DOMAIN,
)


class SiliconFlowAssistConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            return self.async_create_entry(title="SiliconFlow Assist", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_API_KEY): str,
                vol.Optional(CONF_BASE_URL, default=DEFAULT_BASE_URL): str,
                vol.Optional(CONF_CHAT_MODEL, default=DEFAULT_CHAT_MODEL): str,
                vol.Optional(CONF_STT_MODEL, default=DEFAULT_STT_MODEL): str,
                vol.Optional(CONF_TTS_MODEL, default=DEFAULT_TTS_MODEL): str,
                vol.Optional(CONF_TTS_VOICE, default=""): str,
                vol.Optional(CONF_TTS_FORMAT, default=DEFAULT_TTS_FORMAT): vol.In(
                    ["mp3", "opus", "wav", "pcm"]
                ),
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return SiliconFlowAssistOptionsFlowHandler(config_entry)


class SiliconFlowAssistOptionsFlowHandler(config_entries.OptionsFlow):
    def __init__(self, config_entry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = {**self._config_entry.data, **self._config_entry.options}

        schema = vol.Schema(
            {
                vol.Optional(CONF_BASE_URL, default=data.get(CONF_BASE_URL, DEFAULT_BASE_URL)): str,
                vol.Optional(CONF_CHAT_MODEL, default=data.get(CONF_CHAT_MODEL, DEFAULT_CHAT_MODEL)): str,
                vol.Optional(CONF_STT_MODEL, default=data.get(CONF_STT_MODEL, DEFAULT_STT_MODEL)): str,
                vol.Optional(CONF_TTS_MODEL, default=data.get(CONF_TTS_MODEL, DEFAULT_TTS_MODEL)): str,
                vol.Optional(CONF_TTS_VOICE, default=data.get(CONF_TTS_VOICE, "")): str,
                vol.Optional(CONF_TTS_FORMAT, default=data.get(CONF_TTS_FORMAT, DEFAULT_TTS_FORMAT)): vol.In(
                    ["mp3", "opus", "wav", "pcm"]
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
