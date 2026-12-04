"""Punto de entrada: jarvis chat | jarvis voice | jarvis ingest <carpeta>"""
import argparse
import logging
import sys
from pathlib import Path

from jarvis.config import load_config


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="jarvis", description="Asistente personal local con voz")
    parser.add_argument("--config", help="Ruta a config.yaml", default=None)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("chat", help="Conversación por texto (sin audio)")
    sub.add_parser("voice", help="Conversación por voz completa")
    ingest = sub.add_parser("ingest", help="Indexar una carpeta de documentos (.txt, .md)")
    ingest.add_argument("folder", help="Carpeta a indexar")
    serve = sub.add_parser("serve", help="Servidor web para usar Jarvis desde el celular")
    serve.add_argument("--port", type=int, default=8000)
    sub.add_parser("telegram", help="Bot de Telegram (requiere JARVIS_TELEGRAM_TOKEN)")

    args = parser.parse_args(argv)
    config = load_config(args.config)

    if args.command == "chat":
        from jarvis.cli import run_chat

        run_chat(config)
    elif args.command == "voice":
        from jarvis.voice_mode import run_voice

        run_voice(config)
    elif args.command == "ingest":
        from jarvis.memory.vector import DocumentIndex

        index = DocumentIndex(config.memory.vector_db)
        added = index.ingest_folder(Path(args.folder))
        print(f"✅ {added} fragmentos indexados en {config.memory.vector_db}")
    elif args.command == "serve":
        from jarvis.server import run_server

        run_server(config, args.port)
    elif args.command == "telegram":
        from jarvis.telegram_bot import run_telegram

        run_telegram(config)


if __name__ == "__main__":
    sys.exit(main())
