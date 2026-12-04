"""Registro de habilidades: cada skill es una herramienta para el LLM."""
import json
import logging
from typing import Callable

log = logging.getLogger(__name__)


class Skill:
    name: str = ""
    description: str = ""
    parameters: dict = {"type": "object", "properties": {}, "required": []}

    def run(self, **kwargs) -> dict:
        raise NotImplementedError

    def tool_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class SkillRegistry:
    def __init__(self):
        self._skills: dict[str, Skill] = {}

    def register(self, skill: Skill):
        self._skills[skill.name] = skill

    def schemas(self) -> list[dict]:
        return [skill.tool_schema() for skill in self._skills.values()]

    def execute(self, name: str, arguments: dict) -> dict:
        skill = self._skills.get(name)
        if skill is None:
            return {"error": f"Herramienta desconocida: {name}"}
        try:
            return skill.run(**(arguments or {}))
        except Exception as exc:  # el error viaja al LLM para que se recupere
            log.exception("Fallo en skill %s", name)
            return {"error": f"{type(exc).__name__}: {exc}"}


def skill(cls=None, *, name: str | None = None, description: str = "", parameters: dict | None = None):
    """Decorador para definir skills como funciones con estado inyectado."""
    def wrapper(fn: Callable) -> Skill:
        instance = _FunctionSkill(
            fn=fn,
            name=name or fn.__name__,
            description=description or (fn.__doc__ or "").strip(),
            parameters=parameters or {"type": "object", "properties": {}, "required": []},
        )
        return instance
    return wrapper if cls is None else wrapper(cls)


class _FunctionSkill(Skill):
    def __init__(self, fn: Callable, name: str, description: str, parameters: dict):
        self._fn = fn
        self.name = name
        self.description = description
        self.parameters = parameters

    def run(self, **kwargs) -> dict:
        return self._fn(**kwargs)
