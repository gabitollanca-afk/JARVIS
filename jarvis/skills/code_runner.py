"""Habilidad de código: ejecuta Python en un subprocess aislado con timeout."""
import subprocess
import sys
import tempfile
from pathlib import Path

from jarvis.skills.base import Skill


class RunPythonSkill(Skill):
    name = "run_python"
    description = (
        "Ejecuta código Python y devuelve stdout/stderr. Útil para cálculos, "
        "fechas y análisis de datos. No tiene acceso a internet."
    )
    parameters = {
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "Código Python a ejecutar"},
        },
        "required": ["code"],
    }

    def __init__(self, timeout_seconds: int = 20):
        self.timeout_seconds = timeout_seconds

    def run(self, code: str) -> dict:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as fh:
            fh.write(code)
            path = Path(fh.name)
        try:
            completed = subprocess.run(
                [sys.executable, str(path)],
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            return {
                "returncode": completed.returncode,
                "stdout": completed.stdout[-4000:],
                "stderr": completed.stderr[-2000:],
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Timeout: el código tardó más de {self.timeout_seconds}s"}
        finally:
            path.unlink(missing_ok=True)
