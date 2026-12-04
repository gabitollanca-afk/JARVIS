"""Modo voz completo: escucha → transcribe → razona → habla."""
import logging

from jarvis.audio.stt import WhisperSTT
from jarvis.audio.tts import PiperSpeaker
from jarvis.config import JarvisConfig
from jarvis.runtime import build_agent

log = logging.getLogger(__name__)


def run_voice(config: JarvisConfig):
    print("=== Jarvis (modo voz) — Ctrl+C para salir ===")
    speaker = PiperSpeaker(config.voice.tts_model)
    stt = WhisperSTT(config.voice.stt_model, config.voice.language)
    listener = None

    def speak(text: str):
        print(f"🔊 {text}")
        speaker.speak(text)

    agent = build_agent(config, speak=speak)
    speak("Jarvis en línea. ¿En qué puedo servirle?")

    try:
        from jarvis.audio.listener import MicListener

        listener = MicListener(config)
    except RuntimeError as exc:
        print(f"⚠️  {exc}")
        return

    try:
        while True:
            print("🎙️  Escuchando...")
            wav_path = listener.record_utterance()
            if wav_path is None:
                continue
            user_text = stt.transcribe(wav_path)
            if not user_text:
                continue
            print(f"Tú > {user_text}")
            if user_text.lower() in {"salir", "adiós", "hasta luego"}:
                speak("Hasta pronto, señor.")
                break
            reply = agent.handle(user_text)
            speak(reply)
    except KeyboardInterrupt:
        print("\n👋 Jarvis apagado.")
    finally:
        if getattr(agent, "scheduler", None):
            agent.scheduler.stop()
