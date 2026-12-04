"""Ensamblado de Jarvis: construye el agente a partir de la configuración."""
import logging

from jarvis.brain.agent import Agent
from jarvis.brain.llm import OllamaLLM
from jarvis.config import JarvisConfig
from jarvis.memory.store import MemoryStore
from jarvis.skills.base import SkillRegistry
from jarvis.skills.code_runner import RunPythonSkill
from jarvis.skills.documents import SearchDocumentsSkill
from jarvis.skills.files import ListFilesSkill, ReadFileSkill, WriteFileSkill
from jarvis.skills.reminders import ListRemindersSkill, ReminderScheduler, SetReminderSkill
from jarvis.skills.system import CurrentTimeSkill, SystemStatusSkill
from jarvis.skills.web import FetchPageSkill, WebSearchSkill

log = logging.getLogger(__name__)


def build_agent(config: JarvisConfig, speak=None, lazy_extras: bool = True) -> Agent:
    memory = MemoryStore(config.memory.db_path)
    llm = OllamaLLM(config.llm.host, config.llm.model, config.llm.temperature)
    registry = SkillRegistry()

    registry.register(CurrentTimeSkill())
    registry.register(SetReminderSkill(memory))
    registry.register(ListRemindersSkill(memory))
    registry.register(ListFilesSkill(config.memory.workspace))
    registry.register(ReadFileSkill(config.memory.workspace))
    registry.register(WriteFileSkill(config.memory.workspace))
    registry.register(RunPythonSkill(config.skills.code_timeout_seconds))

    _register_optional(registry, config, lazy_extras)

    agent = Agent(llm, registry, memory, personality=config.personality, speak=speak)
    scheduler = ReminderScheduler(memory, announce=speak or (lambda text: print(f"\n🔔 {text}")))
    scheduler.start()
    agent.scheduler = scheduler
    return agent


def _register_optional(registry: SkillRegistry, config: JarvisConfig, lazy: bool):
    try:
        from ddgs import DDGS  # noqa: F401

        registry.register(WebSearchSkill(config.skills.web_results))
        registry.register(FetchPageSkill())
    except ImportError:
        log.info("Sin 'ddgs': habilidades web desactivadas (pip install -e '.[web]')")

    try:
        import psutil  # noqa: F401

        registry.register(SystemStatusSkill())
    except ImportError:
        log.info("Sin 'psutil': habilidad system_status desactivada (pip install -e '.[system]')")

    try:
        index = _load_index(config, lazy)
        if index is not None:
            registry.register(SearchDocumentsSkill(index))
    except ImportError:
        log.info("Sin 'chromadb': búsqueda de documentos desactivada (pip install -e '.[memory]')")


def _load_index(config: JarvisConfig, lazy: bool):
    from jarvis.memory.vector import DocumentIndex

    index = DocumentIndex(config.memory.vector_db)
    if lazy and index.collection.count() == 0:
        return index
    return index
