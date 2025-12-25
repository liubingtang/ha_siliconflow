from __future__ import annotations

from typing import Any

from homeassistant.components.tts import TextToSpeechEntity
from homeassistant.components.tts.const import TtsAudioType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SiliconFlowClient, SiliconFlowConfig, gather_with_timeout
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
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([SiliconFlowTextToSpeechEntity(hass, entry)])


class SiliconFlowTextToSpeechEntity(TextToSpeechEntity):
    _attr_name = "SiliconFlow TTS"
    _attr_unique_id = "siliconflow_assist_tts"

    _attr_supported_languages = ["zh", "zh-CN", "en", "en-US"]
    _attr_default_language = "zh-CN"
    _attr_supported_options = ["voice", "format"]

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    def _client(self) -> SiliconFlowClient:
        data = {**self._entry.data, **self._entry.options}
        cfg = SiliconFlowConfig(
            api_key=data[CONF_API_KEY],
            base_url=data.get(CONF_BASE_URL, DEFAULT_BASE_URL),
            chat_model=data.get(CONF_CHAT_MODEL, DEFAULT_CHAT_MODEL),
            stt_model=data.get(CONF_STT_MODEL, DEFAULT_STT_MODEL),
            tts_model=data.get(CONF_TTS_MODEL, DEFAULT_TTS_MODEL),
            tts_voice=(data.get(CONF_TTS_VOICE) or None),
            tts_format=data.get(CONF_TTS_FORMAT, DEFAULT_TTS_FORMAT),
        )
        return SiliconFlowClient(async_get_clientsession(self.hass), cfg)

    async def async_get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> TtsAudioType:
        client = self._client()
        voice = options.get("voice")
        audio_format = options.get("format")

        try:
            audio = await gather_with_timeout(
                client.tts_speech(message, voice=voice, audio_format=audio_format),
                timeout=90.0,
            )
        except Exception:
            return (None, None)

        data = {**self._entry.data, **self._entry.options}
        ext = audio_format or data.get(CONF_TTS_FORMAT, DEFAULT_TTS_FORMAT)
        return (ext, audio)
