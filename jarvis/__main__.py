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


if __name__ == "__main__":
    sys.exit(main())
