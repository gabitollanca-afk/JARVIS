"""Habilidades de agenda: recordatorios que Jarvis anuncia por voz."""
from datetime import datetime, timedelta

from jarvis.memory.store import MemoryStore
from jarvis.skills.base import Skill

SET_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string", "description": "Qué recordar"},
        "minutes": {"type": "integer", "description": "Dentro de cuántos minutos"},
        "at": {"type": "string", "description": "Alternativa: hora 'HH:MM' de hoy (24h)"},
    },
    "required": ["text"],
}


class SetReminderSkill(Skill):
    name = "set_reminder"
    description = "Programa un recordatorio. Usa 'minutes' o 'at' (uno de los dos)."
    parameters = SET_SCHEMA

    def __init__(self, memory: MemoryStore):
        self.memory = memory

    def run(self, text: str, minutes: int | None = None, at: str | None = None) -> dict:
        now = datetime.now()
        if minutes is not None:
            due = now + timedelta(minutes=int(minutes))
        elif at:
            hour, minute = map(int, at.split(":"))
            due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if due < now:
                due += timedelta(days=1)
        else:
            raise ValueError("Indica 'minutes' o 'at'")

        reminder_id = self.memory.add_reminder(text, due)
        return {"reminder_id": reminder_id, "due_at": due.strftime("%H:%M")}


class ListRemindersSkill(Skill):
    name = "list_reminders"
    description = "Lista los recordatorios pendientes."
    parameters = {"type": "object", "properties": {}}

    def __init__(self, memory: MemoryStore):
        self.memory = memory

    def run(self) -> dict:
        return {"reminders": self.memory.list_reminders()}


class ReminderScheduler:
    """Hilo que vigila recordatorios vencidos y los anuncia (por voz o consola)."""

    def __init__(self, memory: MemoryStore, announce, interval_seconds: float = 15.0):
        import threading

        self.memory = memory
        self.announce = announce
        self.interval = interval_seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="reminders")

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.wait(self.interval):
            for reminder_id, text in self.memory.due_reminders():
                try:
                    self.announce(f"Recordatorio: {text}")
                except Exception:
                    pass
