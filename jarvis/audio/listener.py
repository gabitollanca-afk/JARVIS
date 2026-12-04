"""Entrada de voz: graba un enunciado con micro y detecta fin de frase por silencio (VAD por energía)."""
import tempfile
import wave
from pathlib import Path

import numpy as np

try:
    import sounddevice as sd
except ImportError:
    sd = None


class MicListener:
    def __init__(self, config):
        if sd is None:
            raise RuntimeError("Instala las dependencias de voz: pip install -e '.[voice]'")
        self.config = config

    def record_utterance(self) -> Path | None:
        """Graba hasta detectar `silence_seconds` de silencio tras empezar a hablar."""
        cfg = self.config
        block_frames = int(cfg.sample_rate * 0.1)  # bloques de 100 ms
        silence_needed = int(cfg.silence_seconds / 0.1)
        max_blocks = int(cfg.max_utterance_seconds / 0.1)

        blocks: list[np.ndarray] = []
        state = {"speech": False, "silence": 0, "done": False}

        def callback(indata, frames_count, time_info, status):
            if state["done"]:
                return
            block = indata[:, 0]
            rms = float(np.sqrt(np.mean(block ** 2)))
            voiced = rms > cfg.energy_threshold
            if voiced:
                state["speech"] = True
                state["silence"] = 0
            elif state["speech"]:
                state["silence"] += 1
            blocks.append(block.copy())
            if (state["speech"] and state["silence"] >= silence_needed) or len(blocks) >= max_blocks:
                state["done"] = True

        with sd.InputStream(
            samplerate=cfg.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=block_frames,
            callback=callback,
        ):
            while not state["done"]:
                sd.sleep(50)

        if not state["speech"]:
            return None

        audio = np.concatenate(blocks)
        wav_path = Path(tempfile.gettempdir()) / "jarvis_utterance.wav"
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(cfg.sample_rate)
            wf.writeframes((audio * 32767).astype(np.int16).tobytes())
        return wav_path
