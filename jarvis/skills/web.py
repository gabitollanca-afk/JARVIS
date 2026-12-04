"""Habilidades de web: búsqueda DuckDuckGo y lectura de páginas (sin API key)."""
import re
from html.parser import HTMLParser

import requests

from jarvis.skills.base import Skill

HEADERS = {"User-Agent": "Mozilla/5.0 (Jarvis personal assistant)"}


class _TextExtractor(HTMLParser):
    _SKIP = {"script", "style", "noscript"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth and data.strip():
            self.parts.append(data.strip())


def _html_to_text(html: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(html)
    return re.sub(r"\s+", " ", " ".join(extractor.parts))


class WebSearchSkill(Skill):
    name = "web_search"
    description = "Busca en la web con DuckDuckGo y devuelve títulos, URLs y resúmenes."
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Consulta de búsqueda"},
        },
        "required": ["query"],
    }

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    def run(self, query: str) -> dict:
        from ddgs import DDGS

        results = DDGS().text(query, max_results=self.max_results)
        return {
            "results": [
                {"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
                for r in results
            ]
        }


class FetchPageSkill(Skill):
    name = "fetch_page"
    description = "Descarga una página web y devuelve su texto plano (máx. 6000 caracteres)."
    parameters = {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "URL http(s) a leer"},
        },
        "required": ["url"],
    }

    def run(self, url: str) -> dict:
        if not url.startswith(("http://", "https://")):
            raise ValueError("URL inválida")
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
        return {"url": url, "text": _html_to_text(response.text)[:6000]}
