"""Configuración de Jarvis: carga config.yaml y resuelve rutas de usuario."""
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


def expand(path: str | Path) -> Path:
    return Path(os.path.expanduser(str(path)))


@dataclass
class LLMConfig:
    host: str = "http://localhost:11434"
    model: str = "llama3.1:8b"
    temperature: float = 0.4
    max_history: int = 12


@dataclass
class MemoryConfig:
    db_path: Path = Path.home() / ".jarvis" / "memory.db"
    vector_db: Path = Path.home() / ".jarvis" / "chroma"
    workspace: Path = Path.home() / ".jarvis" / "workspace"


@dataclass
class VoiceConfig:
    stt_model: str = "small"
    language: str = "es"
    silence_seconds: float = 1.2
    max_utterance_seconds: float = 20.0
    energy_threshold: float = 0.01
    sample_rate: int = 16000
    tts_model: Path = Path.home() / ".jarvis" / "voices" / "es_ES-carlfm-x_low.onnx"


@dataclass
class SkillsConfig:
    code_timeout_seconds: int = 20
    web_results: int = 5


@dataclass
class JarvisConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    skills: SkillsConfig = field(default_factory=SkillsConfig)
    personality: str = "Eres Jarvis, un asistente personal útil y conciso que habla en español."


def _populate(cls, data: dict):
    kwargs = {}
    for f in cls.__dataclass_fields__.values():
        if f.name in data:
            value = data[f.name]
            if f.type is Path or f.type == "Path":
                value = expand(value)
            kwargs[f.name] = value
    return cls(**kwargs)


def load_config(path: str | Path | None = None) -> JarvisConfig:
    candidates = [Path(path)] if path else [
        Path("config.yaml"),
        Path.home() / ".jarvis" / "config.yaml",
    ]
    data = {}
    for candidate in candidates:
        if candidate.exists():
            data = yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
            break

    cfg = JarvisConfig(
        llm=_populate(LLMConfig, data.get("llm", {})),
        memory=_populate(MemoryConfig, data.get("memory", {})),
        voice=_populate(VoiceConfig, data.get("voice", {})),
        skills=_populate(SkillsConfig, data.get("skills", {})),
    )
    cfg.personality = data.get("personality", cfg.personality).strip()

    cfg.memory.db_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.memory.vector_db.mkdir(parents=True, exist_ok=True)
    cfg.memory.workspace.mkdir(parents=True, exist_ok=True)
    cfg.voice.tts_model.parent.mkdir(parents=True, exist_ok=True)
    return cfg
