"""Habilidad RAG: búsqueda semántica sobre los documentos indexados."""
from jarvis.memory.vector import DocumentIndex
from jarvis.skills.base import Skill


class SearchDocumentsSkill(Skill):
    name = "search_documents"
    description = (
        "Busca en los documentos personales indexados (notas, textos) y "
        "devuelve los fragmentos más relevantes."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Qué buscar en los documentos"},
        },
        "required": ["query"],
    }

    def __init__(self, index: DocumentIndex):
        self.index = index

    def run(self, query: str) -> dict:
        hits = self.index.search(query, k=4)
        if not hits:
            return {"results": [], "note": "No hay documentos indexados. Usa 'jarvis ingest <carpeta>'."}
        return {"results": hits}
