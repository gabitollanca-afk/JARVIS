"""Habilidades de archivos: limitadas al workspace de Jarvis por seguridad."""
from pathlib import Path

from jarvis.skills.base import Skill

LIST_SCHEMA = {
    "type": "object",
    "properties": {
        "subfolder": {"type": "string", "description": "Subcarpeta relativa (opcional)"},
    },
}

READ_SCHEMA = {
    "type": "object",
    "properties": {
        "path": {"type": "string", "description": "Ruta relativa al workspace"},
    },
    "required": ["path"],
}

WRITE_SCHEMA = {
    "type": "object",
    "properties": {
        "path": {"type": "string", "description": "Ruta relativa al workspace"},
        "content": {"type": "string", "description": "Contenido a escribir"},
    },
    "required": ["path", "content"],
}


class ListFilesSkill(Skill):
    name = "list_files"
    description = "Lista los archivos del workspace privado de Jarvis."
    parameters = LIST_SCHEMA

    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()

    def run(self, subfolder: str = "") -> dict:
        base = self._resolve(subfolder)
        entries = sorted(str(p.relative_to(self.workspace)) for p in base.rglob("*") if p.is_file())
        return {"files": entries[:200], "count": len(entries)}

    def _resolve(self, relative: str) -> Path:
        target = (self.workspace / relative).resolve()
        if self.workspace not in target.parents and target != self.workspace:
            raise ValueError("Ruta fuera del workspace")
        return target


class ReadFileSkill(ListFilesSkill):
    name = "read_file"
    description = "Lee un archivo de texto del workspace de Jarvis."
    parameters = READ_SCHEMA

    def run(self, path: str) -> dict:
        target = self._resolve(path)
        content = target.read_text(encoding="utf-8", errors="ignore")
        return {"path": path, "content": content[:8000]}


class WriteFileSkill(ListFilesSkill):
    name = "write_file"
    description = "Escribe (o sobrescribe) un archivo de texto en el workspace de Jarvis."
    parameters = WRITE_SCHEMA

    def run(self, path: str, content: str) -> dict:
        target = self._resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"written": path, "bytes": len(content.encode("utf-8"))}
