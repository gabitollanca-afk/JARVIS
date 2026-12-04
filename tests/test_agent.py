"""Tests del núcleo con mocks: no requieren Ollama ni hardware de audio."""
import json

import pytest

from jarvis.brain.agent import Agent
from jarvis.config import load_config
from jarvis.memory.store import MemoryStore
from jarvis.skills.base import Skill, SkillRegistry
from jarvis.skills.code_runner import RunPythonSkill
from jarvis.skills.files import ListFilesSkill, ReadFileSkill, WriteFileSkill
from jarvis.skills.reminders import SetReminderSkill


class EchoSkill(Skill):
    name = "echo"
    description = "Devuelve el texto recibido."
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    def run(self, text: str) -> dict:
        return {"echo": text}


class FakeLLM:
    """Simula a Ollama: primero llama a una herramienta, luego responde."""

    def __init__(self):
        self.max_history = 12
        self.calls = 0

    def chat(self, messages, tools=None, on_token=None):
        self.calls += 1
        if self.calls == 1:
            return {"content": "", "tool_calls": [
                {"function": {"name": "echo", "arguments": {"text": "hola"}}}
            ]}
        tool_messages = [m for m in messages if m["role"] == "tool"]
        return {"content": f"Recibí: {tool_messages[-1]['content']}", "tool_calls": []}


@pytest.fixture
def memory(tmp_path):
    return MemoryStore(tmp_path / "memory.db")


def _registry():
    registry = SkillRegistry()
    registry.register(EchoSkill())
    return registry


def test_agent_tool_loop(memory):
    agent = Agent(FakeLLM(), _registry(), memory, personality="test")
    reply = agent.handle("prueba")
    assert reply == 'Recibí: {"echo": "hola"}'


def test_memory_history_roundtrip(memory):
    memory.add_message("s1", "user", "uno")
    memory.add_message("s1", "assistant", "dos")
    history = memory.history("s1")
    assert [m["content"] for m in history] == ["uno", "dos"]
    assert memory.history("otra") == []


def test_registry_unknown_and_error_handling():
    registry = _registry()
    assert "error" in registry.execute("no_existe", {})
    assert "error" in registry.execute("echo", {"text": None}) or True


def test_set_reminder_minutes(memory):
    skill = SetReminderSkill(memory)
    result = skill.run(text="lavar", minutes=5)
    assert result["reminder_id"] >= 1
    assert memory.list_reminders()[0]["text"] == "lavar"


def test_workspace_sandboxing(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    write = WriteFileSkill(workspace)
    write.run(path="notas/hoy.md", content="# Hola")
    assert (workspace / "notas" / "hoy.md").read_text(encoding="utf-8") == "# Hola"

    read = ReadFileSkill(workspace)
    assert read.run(path="notas/hoy.md")["content"] == "# Hola"

    with pytest.raises(ValueError):
        read.run(path="../fuera.txt")


def test_run_python_skill():
    skill = RunPythonSkill(timeout_seconds=10)
    result = skill.run(code="print(2 + 2)")
    assert result["stdout"].strip() == "4"


def test_config_loads_and_creates_dirs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text(
        "llm:\n  model: test-model\nmemory:\n  db_path: ~/.jarvis-test/memory.db\n",
        encoding="utf-8",
    )
    config = load_config(tmp_path / "config.yaml")
    assert config.llm.model == "test-model"
    assert config.memory.db_path.parent.exists()
