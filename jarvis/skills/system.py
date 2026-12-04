"""Habilidades de contexto: hora, fecha y estado del sistema (psutil opcional)."""
from datetime import datetime

from jarvis.skills.base import Skill


class CurrentTimeSkill(Skill):
    name = "current_time"
    description = "Devuelve la fecha y hora actuales del sistema."
    parameters = {"type": "object", "properties": {}}

    def run(self) -> dict:
        now = datetime.now()
        return {
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"),
            "weekday": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][now.weekday()],
        }


class SystemStatusSkill(Skill):
    name = "system_status"
    description = "Devuelve uso de CPU, memoria y batería del equipo."
    parameters = {"type": "object", "properties": {}}

    def run(self) -> dict:
        import psutil

        battery = psutil.sensors_battery()
        return {
            "cpu_percent": psutil.cpu_percent(interval=0.5),
            "ram_percent": psutil.virtual_memory().percent,
            "battery_percent": battery.percent if battery else None,
            "plugged": battery.power_plugged if battery else None,
        }
