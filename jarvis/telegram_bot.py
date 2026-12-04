"""Bot de Telegram: habla con Jarvis desde cualquier parte del mundo.

Requiere un token de @BotFather en la variable JARVIS_TELEGRAM_TOKEN.
Los componentes pesados (Whisper, Piper) se inicializan al primer mensaje.
"""
import asyncio
import logging
import os
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)


class Lazy:
    def __init__(self, factory):
        self._factory = factory
        self._instance = None
        self._lock = asyncio.Lock()

    async def get(self):
        async with self._lock:
            if self._instance is None:
                self._instance = await asyncio.get_running_loop().run_in_executor(
                    None, self._factory
                )
            return self._instance


def run_telegram(config):
    token = os.environ.get("JARVIS_TELEGRAM_TOKEN")
    if not token:
        raise SystemExit(
            "Define JARVIS_TELEGRAM_TOKEN (créalo hablando con @BotFather en Telegram)"
        )

    from telegram import Update
    from telegram.ext import (
        ApplicationBuilder,
        CommandHandler,
        MessageHandler,
        filters,
    )

    agent_lazy = Lazy(lambda: _build_agent(config))
    stt_lazy = Lazy(lambda: _build_stt(config))
    speaker_lazy = Lazy(lambda: _build_speaker(config))

    async def _run_blocking(fn, *args):
        return await asyncio.get_running_loop().run_in_executor(None, fn, *args)

    async def start(update: Update, context):
        await update.message.reply_text(
            "🤖 Jarvis en línea, señor. Escríbeme o mándame una nota de voz."
        )

    async def on_text(update: Update, context):
        reply = await _run_blocking(agent_lazy.get().handle, update.message.text, "telegram")
        await update.message.reply_text(reply)

    async def on_voice(update: Update, context):
        status = await update.message.reply_text("🎙️ Escuchando…")
        telegram_file = await update.message.voice.get_file()
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as fh:
            await telegram_file.download_to_drive(fh.name)
            audio_path = Path(fh.name)
        try:
            user_text = await _run_blocking(stt_lazy.get().transcribe, audio_path)
            if not user_text:
                await status.edit_text("No pude entenderte; manda la nota de nuevo.")
                return
            reply = await _run_blocking(agent_lazy.get().handle, user_text, "telegram")
            await status.edit_text(reply)
            try:
                wav_path = audio_path.with_suffix(".reply.wav")
                import wave

                with wave.open(str(wav_path), "wb") as wf:
                    speaker = await speaker_lazy.get()
                    speaker.voice.synthesize(reply, wf)
                with wav_path.open("rb") as audio_fh:
                    await update.message.reply_audio(audio_fh)
                wav_path.unlink(missing_ok=True)
            except Exception:
                log.exception("No pude enviar respuesta de voz")
        finally:
            audio_path.unlink(missing_ok=True)

    application = ApplicationBuilder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    application.add_handler(MessageHandler(filters.VOICE, on_voice))

    print("=== Jarvis Telegram ===")
    print("Bot conectado. Escríbele desde Telegram (desde cualquier red).")
    application.run_polling()


def _build_agent(config):
    from jarvis.runtime import build_agent

    return build_agent(config, speak=lambda text: print(f"🔔 {text}"))


def _build_stt(config):
    from jarvis.audio.stt import WhisperSTT

    return WhisperSTT(config.voice.stt_model, config.voice.language)


def _build_speaker(config):
    from jarvis.audio.tts import PiperSpeaker

    return PiperSpeaker(config.voice.tts_model)
