"""Tests del servidor web con agente falso (sin Whisper ni Piper)."""
import io

import pytest

flask = pytest.importorskip("flask")

from jarvis.config import load_config
from jarvis.server import create_app


class FakeAgent:
    def handle(self, text, session="default"):
        return f"eco: {text}"


class FakeSpeaker:
    def synthesize(self, wave_file, text):
        wave_file.setnchannels(1)
        wave_file.setsampwidth(2)
        wave_file.setframerate(16000)
        wave_file.writeframes(b"\x00\x00" * 100)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(tmp_path / "missing.yaml")
    app = create_app(config, agent=FakeAgent())
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_serves_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"J.A.R.V.I.S." in response.data


def test_health(client):
    data = client.get("/api/health").get_json()
    assert data["status"] == "ok"


def test_chat_endpoint(client):
    response = client.post("/api/chat", json={"text": "hola"})
    assert response.get_json() == {"reply": "eco: hola"}


def test_chat_requires_text(client):
    assert client.post("/api/chat", json={}).status_code == 400


def test_voice_requires_file(client):
    assert client.post("/api/voice").status_code == 400
