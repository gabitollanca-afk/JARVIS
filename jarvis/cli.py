"""Modo texto de Jarvis: para usar y probar sin micrófono."""
from jarvis.brain.llm import OllamaLLM
from jarvis.config import JarvisConfig
from jarvis.runtime import build_agent


def run_chat(config: JarvisConfig):
    print("=== Jarvis (modo texto) — 'salir' para terminar ===")
    if not OllamaLLM(config.llm.host, config.llm.model).health():
        print(f"⚠️  Ollama no responde en {config.llm.host}. ¿Está corriendo? (instala: https://ollama.com)")
        return
    print(f"🧠 Modelo: {config.llm.model}")

    agent = build_agent(config)
    print("✅ Jarvis listo.\n")
    try:
        while True:
            try:
                user_text = input("Tú > ").strip()
            except EOFError:
                break
            if not user_text or user_text.lower() in {"salir", "exit", "quit"}:
                break
            print("Jarvis > ", end="", flush=True)
            print(agent.handle(user_text), "\n")
    except KeyboardInterrupt:
        pass
    finally:
        if getattr(agent, "scheduler", None):
            agent.scheduler.stop()
