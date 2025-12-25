from __future__ import annotations

from typing import Literal

from homeassistant import intent
from homeassistant.components.conversation import agent
from homeassistant.components.conversation.chat_log import AssistantContent, ChatLog
from homeassistant.components.conversation.entity import ConversationEntity
from homeassistant.components.conversation.models import ConversationInput, ConversationResult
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
    DOMAIN,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([SiliconFlowConversationEntity(hass, entry)])


class SiliconFlowConversationEntity(ConversationEntity):
    _attr_name = "SiliconFlow Conversation"
    _attr_unique_id = "siliconflow_assist_conversation"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        return "*"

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

    async def _async_handle_message(
        self, user_input: ConversationInput, chat_log: ChatLog
    ) -> ConversationResult:
        client = self._client()

        messages: list[dict[str, str]] = []
        for item in chat_log.content:
            if item.role == "user" and item.content is not None:
                messages.append({"role": "user", "content": item.content})
            elif item.role == "assistant" and getattr(item, "content", None):
                messages.append({"role": "assistant", "content": item.content})

        messages.append({"role": "user", "content": user_input.text})

        text = await gather_with_timeout(client.chat(messages), timeout=90.0)

        chat_log.async_add_assistant_content_without_tools(
            AssistantContent(agent_id=user_input.agent_id, content=text)
        )

        response = intent.IntentResponse(language=user_input.language)
        response.async_set_speech(text)
        return agent.ConversationResult(
            conversation_id=user_input.conversation_id,
            response=response,
            continue_conversation=chat_log.continue_conversation,
        )
