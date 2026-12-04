"""Agente Jarvis: bucle de razonamiento con herramientas (tool-calling)."""
import json
import logging
from datetime import datetime
from typing import Callable

from jarvis.brain.llm import OllamaLLM
from jarvis.memory.store import MemoryStore
from jarvis.skills.base import SkillRegistry

log = logging.getLogger(__name__)

MAX_STEPS = 6


class Agent:
    def __init__(
        self,
        llm: OllamaLLM,
        registry: SkillRegistry,
        memory: MemoryStore,
        personality: str,
        speak: Callable[[str], None] | None = None,
    ):
        self.llm = llm
        self.registry = registry
        self.memory = memory
        self.personality = personality
        self.speak = speak

    def _system_prompt(self) -> str:
        now = datetime.now().strftime("%A %d de %B de %Y, %H:%M")
        return (
            f"{self.personality}\n\n"
            f"Fecha y hora actuales: {now}.\n"
            "Si necesitas datos del mundo real (archivos, web, hora, código), "
            "usa una herramienta antes de responder."
        )

    def handle(self, user_text: str, session: str = "default") -> str:
        self.memory.add_message(session, "user", user_text)
        messages = [
            {"role": "system", "content": self._system_prompt()},
            *self.memory.history(session, limit=self.llm.max_history),
        ]

        for _ in range(MAX_STEPS):
            response = self.llm.chat(messages, tools=self.registry.schemas())

            if not response["tool_calls"]:
                reply = response["content"].strip() or "No tengo respuesta para eso."
                self.memory.add_message(session, "assistant", reply)
                return reply

            messages.append({
                "role": "assistant",
                "content": response["content"],
                "tool_calls": response["tool_calls"],
            })
            for call in response["tool_calls"]:
                result = self._execute(call)
                messages.append({
                    "role": "tool",
                    "content": json.dumps(result, ensure_ascii=False, default=str),
                })

        reply = "He alcanzado el límite de pasos sin resolver la tarea."
        self.memory.add_message(session, "assistant", reply)
        return reply

    def _execute(self, call: dict) -> dict:
        function = call.get("function", {})
        name = function.get("name", "")
        arguments = function.get("arguments") or {}
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = {}
        log.info("Herramienta %s(%s)", name, arguments)
        return self.registry.execute(name, arguments)
