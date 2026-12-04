"""Salida de voz: Piper TTS local con voces en español."""
import subprocess
import sys
import tempfile
import wave
from pathlib import Path


def _play_wav(path: Path):
    if sys.platform == "darwin":
        subprocess.run(["afplay", str(path)], check=False)
    elif sys.platform.startswith("linux"):
        subprocess.run(["aplay", str(path)], check=False)
    else:
        subprocess.run(
            ["powershell", "-c", f"(New-Object Media.SoundPlayer '{path}').PlaySync();"],
            check=False,
        )


class PiperSpeaker:
    def __init__(self, model_path: Path):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"Modelo Piper no encontrado: {model_path}. "
                "Descarga una voz de https://github.com/rhasspy/piper/blob/master/VOICES.md"
            )
        from piper import PiperVoice

        self.voice = PiperVoice.load(str(model_path))

    def speak(self, text: str):
        text = text.strip()
        if not text:
            return
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fh:
            wav_path = Path(fh.name)
        with wave.open(str(wav_path), "wb") as wf:
            self.voice.synthesize(text, wf)
        _play_wav(wav_path)
        wav_path.unlink(missing_ok=True)
