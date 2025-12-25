from __future__ import annotations

from homeassistant.components.stt import (
    AudioBitRates,
    AudioChannels,
    AudioCodecs,
    AudioFormats,
    AudioSampleRates,
    SpeechResult,
    SpeechResultState,
    SpeechToTextEntity,
)
from homeassistant.components.stt.models import SpeechMetadata
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SiliconFlowClient, SiliconFlowConfig, gather_with_timeout, read_stream_fully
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
    async_add_entities([SiliconFlowSpeechToTextEntity(hass, entry)])


class SiliconFlowSpeechToTextEntity(SpeechToTextEntity):
    _attr_name = "SiliconFlow STT"
    _attr_unique_id = "siliconflow_assist_stt"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    @property
    def supported_languages(self) -> list[str]:
        return ["zh", "zh-CN", "en", "en-US"]

    @property
    def supported_formats(self) -> list[AudioFormats]:
        return [AudioFormats.WAV, AudioFormats.OGG]

    @property
    def supported_codecs(self) -> list[AudioCodecs]:
        return [AudioCodecs.PCM, AudioCodecs.OPUS]

    @property
    def supported_bit_rates(self) -> list[AudioBitRates]:
        return [
            AudioBitRates.BITRATE_8,
            AudioBitRates.BITRATE_16,
            AudioBitRates.BITRATE_24,
            AudioBitRates.BITRATE_32,
        ]

    @property
    def supported_sample_rates(self) -> list[AudioSampleRates]:
        return [
            AudioSampleRates.SAMPLERATE_8000,
            AudioSampleRates.SAMPLERATE_16000,
            AudioSampleRates.SAMPLERATE_44100,
            AudioSampleRates.SAMPLERATE_48000,
        ]

    @property
    def supported_channels(self) -> list[AudioChannels]:
        return [AudioChannels.CHANNEL_MONO, AudioChannels.CHANNEL_STEREO]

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

    async def async_process_audio_stream(
        self, metadata: SpeechMetadata, stream
    ) -> SpeechResult:
        audio_bytes = await read_stream_fully(stream)
        ext = "wav" if metadata.format == AudioFormats.WAV else "ogg"
        filename = f"audio.{ext}"

        client = self._client()
        try:
            text = await gather_with_timeout(
                client.stt_transcribe(audio_bytes, filename), timeout=90.0
            )
            return SpeechResult(text=text, result=SpeechResultState.SUCCESS)
        except Exception:
            return SpeechResult(text=None, result=SpeechResultState.ERROR)
