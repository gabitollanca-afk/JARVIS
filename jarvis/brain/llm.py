"""Cliente de Ollama: chat con streaming NDJSON y soporte de herramientas."""
import json
from typing import Callable

import requests


class OllamaLLM:
    def __init__(self, host: str, model: str, temperature: float = 0.4):
        self.host = host.rstrip("/")
        self.model = model
        self.temperature = temperature

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> dict:
        """Devuelve {"content": str, "tool_calls": [{"function": {...}}, ...]}."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": self.temperature},
        }
        if tools:
            payload["tools"] = tools

        content_parts: list[str] = []
        tool_calls: list[dict] = []
        with requests.post(f"{self.host}/api/chat", json=payload, stream=True, timeout=300) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                message = data.get("message", {})
                token = message.get("content") or ""
                if token:
                    content_parts.append(token)
                    if on_token:
                        on_token(token)
                for call in message.get("tool_calls") or []:
                    tool_calls.append(call)
                if data.get("done"):
                    break

        return {"content": "".join(content_parts), "tool_calls": tool_calls}

    def health(self) -> bool:
        try:
            return requests.get(f"{self.host}/api/tags", timeout=5).ok
        except requests.RequestException:
            return False
