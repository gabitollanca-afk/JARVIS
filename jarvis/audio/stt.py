"""Transcripción local con faster-whisper."""
from pathlib import Path


class WhisperSTT:
    def __init__(self, model_size: str = "small", language: str = "es"):
        from faster_whisper import WhisperModel

        self.language = language
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")

    def transcribe(self, wav_path: Path) -> str:
        segments, _ = self.model.transcribe(str(wav_path), language=self.language, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()
