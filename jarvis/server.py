"""Servidor web para usar Jarvis desde el celular (misma red WiFi).

Expone una interfaz móvil con chat de texto y notas de voz. Los componentes
pesados (Whisper, Piper, agente) se inicializan al primer uso.
"""
import socket
import tempfile
import threading
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory


class Lazy:
    """Inicializa un componente costoso solo al primer uso (thread-safe)."""

    def __init__(self, factory):
        self._factory = factory
        self._instance = None
        self._lock = threading.Lock()

    def set_instance(self, instance):
        self._instance = instance

    def get(self):
        with self._lock:
            if self._instance is None:
                self._instance = self._factory()
            return self._instance


def create_app(config, agent=None) -> Flask:
    static_dir = Path(__file__).parent / "static"
    app = Flask(__name__, static_folder=str(static_dir), static_url_path="/static")
    audio_cache = config.memory.db_path.parent / "web_audio"
    audio_cache.mkdir(parents=True, exist_ok=True)

    agent_lazy = Lazy(lambda: _build_agent(config))
    if agent is not None:
        agent_lazy.set_instance(agent)
    stt_lazy = Lazy(lambda: _build_stt(config))
    speaker_lazy = Lazy(lambda: _build_speaker(config))

    @app.get("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "model": config.llm.model})

    @app.post("/api/chat")
    def chat():
        data = request.get_json(silent=True) or {}
        text = (data.get("text") or "").strip()
        if not text:
            return jsonify({"error": "Falta el campo 'text'"}), 400
        reply = agent_lazy.get().handle(text, session="web")
        return jsonify({"reply": reply})

    @app.post("/api/voice")
    def voice():
        if "audio" not in request.files:
            return jsonify({"error": "Falta el archivo de audio"}), 400
        upload = request.files["audio"]
        suffix = Path(upload.filename or "audio.wav").suffix or ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as fh:
            upload.save(fh.name)
            audio_path = Path(fh.name)

        try:
            user_text = stt_lazy.get().transcribe(audio_path)
            if not user_text:
                return jsonify({"error": "No pude entenderte; graba más cerca"}), 400
            reply = agent_lazy.get().handle(user_text, session="web")

            import wave

            wav_name = f"{uuid.uuid4().hex}.wav"
            wav_path = audio_cache / wav_name
            with wave.open(str(wav_path), "wb") as wf:
                speaker_lazy.get().synthesize(wf, reply)
            return jsonify({"heard": user_text, "reply": reply, "audio": f"/audio/{wav_name}"})
        finally:
            audio_path.unlink(missing_ok=True)

    @app.get("/audio/<name>")
    def audio(name: str):
        return send_from_directory(audio_cache, name)

    return app


def _build_agent(config):
    from jarvis.runtime import build_agent

    return build_agent(config, speak=lambda text: print(f"🔔 {text}"))


def _build_stt(config):
    from jarvis.audio.stt import WhisperSTT

    return WhisperSTT(config.voice.stt_model, config.voice.language)


def _build_speaker(config):
    from jarvis.audio.tts import PiperSpeaker

    return _SpeakerAdapter(PiperSpeaker(config.voice.tts_model))


class _SpeakerAdapter:
    """Adapta PiperSpeaker para escribir la respuesta en un archivo wave."""

    def __init__(self, speaker):
        self._speaker = speaker

    def synthesize(self, wave_file, text: str):
        self._speaker.voice.synthesize(text, wave_file)


def run_server(config, port: int = 8000):
    app = create_app(config)
    ip = _lan_ip()
    print("=== Jarvis Web (para tu celular) ===")
    print(f"1. Conecta el celular a la MISMA red WiFi que esta máquina")
    print(f"2. Abre en el navegador del celular:  http://{ip}:{port}")
    print(f"3. Opcional: 'Añadir a pantalla de inicio' para que sea una app")
    print(f"   (esta máquina: {_lan_ip()}; el servidor solo escucha en tu red local)")
    app.run(host="0.0.0.0", port=port, threaded=True)


def _lan_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("10.255.255.255", 1))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()
