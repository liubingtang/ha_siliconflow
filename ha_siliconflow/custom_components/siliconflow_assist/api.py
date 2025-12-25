from __future__ import annotations

from collections.abc import AsyncIterable

import asyncio
from dataclasses import dataclass
import json
from typing import Any

from aiohttp import ClientResponseError, FormData


@dataclass(frozen=True)
class SiliconFlowConfig:
    api_key: str
    base_url: str
    chat_model: str
    stt_model: str
    tts_model: str
    tts_voice: str | None
    tts_format: str


class SiliconFlowClient:
    def __init__(self, session, config: SiliconFlowConfig) -> None:
        self._session = session
        self._config = config

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._config.api_key}"}

    async def chat(self, messages: list[dict[str, Any]]) -> str:
        url = f"{self._config.base_url}/chat/completions"
        payload = {
            "model": self._config.chat_model,
            "messages": messages,
        }
        async with self._session.post(url, headers=self._headers(), json=payload) as resp:
            resp.raise_for_status()
            data = await resp.json()

        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as err:
            raise ValueError(f"Unexpected chat response: {json.dumps(data, ensure_ascii=False)}") from err

    async def stt_transcribe(self, audio_bytes: bytes, filename: str) -> str | None:
        url = f"{self._config.base_url}/audio/transcriptions"
        form = FormData()
        form.add_field("file", audio_bytes, filename=filename)
        form.add_field("model", self._config.stt_model)

        async with self._session.post(url, headers=self._headers(), data=form) as resp:
            resp.raise_for_status()
            data = await resp.json()

        text = data.get("text")
        if isinstance(text, str) and text.strip():
            return text
        return None

    async def tts_speech(self, text: str, *, voice: str | None = None, audio_format: str | None = None) -> bytes:
        url = f"{self._config.base_url}/audio/speech"
        payload: dict[str, Any] = {
            "model": self._config.tts_model,
            "input": text,
            "format": audio_format or self._config.tts_format,
        }

        use_voice = voice if voice is not None else self._config.tts_voice
        if use_voice:
            payload["voice"] = use_voice

        async with self._session.post(url, headers={**self._headers(), "Content-Type": "application/json"}, json=payload) as resp:
            resp.raise_for_status()
            return await resp.read()


async def read_stream_fully(stream: AsyncIterable[bytes], *, max_bytes: int = 25 * 1024 * 1024) -> bytes:
    chunks: list[bytes] = []
    total = 0
    async for chunk in stream:
        chunks.append(chunk)
        total += len(chunk)
        if total > max_bytes:
            raise ValueError("Audio stream too large")
    return b"".join(chunks)


async def gather_with_timeout(coro, timeout: float = 60.0):
    return await asyncio.wait_for(coro, timeout=timeout)
