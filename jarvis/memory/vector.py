"""Índice semántico de documentos con ChromaDB (embeddings locales por defecto).

Uso: `jarvis ingest <carpeta>` indexa .txt y .md; el agente los consulta
con la habilidad `search_documents`.
"""
import logging
from pathlib import Path

log = logging.getLogger(__name__)

CHUNK_CHARS = 1200
CHUNK_OVERLAP = 150


class DocumentIndex:
    def __init__(self, persist_dir: Path):
        import chromadb

        self.client = chromadb.PersistentClient(path=str(persist_dir))
        self.collection = self.client.get_or_create_collection("documents")

    def ingest_folder(self, folder: Path) -> int:
        folder = Path(folder)
        files = [p for p in folder.rglob("*") if p.suffix.lower() in {".txt", ".md"} and p.is_file()]
        added = 0
        for path in files:
            text = path.read_text(encoding="utf-8", errors="ignore")
            chunks = self._chunk(text)
            if not chunks:
                continue
            self.collection.upsert(
                ids=[f"{path}::{i}" for i in range(len(chunks))],
                documents=chunks,
                metadatas=[{"source": str(path)} for _ in chunks],
            )
            added += len(chunks)
        log.info("Indexados %d fragmentos de %d archivos", added, len(files))
        return added

    def search(self, query: str, k: int = 4) -> list[dict]:
        if self.collection.count() == 0:
            return []
        result = self.collection.query(query_texts=[query], n_results=min(k, self.collection.count()))
        hits = []
        for doc, meta in zip(result["documents"][0], result["metadatas"][0]):
            hits.append({"source": meta.get("source", "?"), "text": doc})
        return hits

    @staticmethod
    def _chunk(text: str) -> list[str]:
        text = " ".join(text.split())
        chunks = []
        start = 0
        while start < len(text):
            chunks.append(text[start:start + CHUNK_CHARS])
            start += CHUNK_CHARS - CHUNK_OVERLAP
        return chunks
