# 🎩 Jarvis — Asistente personal de voz, 100% local y privado

Tu propio Jarvis estilo Iron Man: **escucha, razona, actúa y habla**, con el cerebro
corriendo entero en tu máquina. Nada sale a la nube: ni tu voz, ni tus documentos,
ni tus conversaciones.

```
 🎙️ Micro ──▶ Whisper (STT) ──▶ Ollama (LLM) ──▶ Piper (TTS) ──▶ 🔊 Altavoz
                                    │
                     ┌──────────────┼───────────────┐
                Habilidades:   Memoria SQLite +   Recordatorios
                web · código · RAG Chroma        con anuncio por voz
                archivos · sistema
```

## Componentes (todo open-source y local)

| Capa | Tecnología | Rol |
|------|-----------|-----|
| Cerebro | [Ollama](https://ollama.com) (Llama 3.1 / Qwen 2.5) | Razonamiento y tool-calling |
| Oídos | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Transcripción de voz |
| Voz | [Piper](https://github.com/rhasspy/piper) | Síntesis de voz en español |
| Memoria | SQLite + [ChromaDB](https://www.trychroma.com) | Conversaciones + búsqueda semántica de documentos |
| Habilidades | Python | Web, código, archivos, recordatorios, estado del sistema |

## Instalación

Requisitos: Python 3.10+, [Ollama](https://ollama.com) instalado, micrófono y altavoces.

```bash
# 1. Cerebro: descarga un modelo (elige según tu RAM/VRAM)
ollama pull llama3.1:8b        # 8 GB RAM — recomendado
# ollama pull qwen2.5:7b-instruct    # alternativa, muy bueno en español
# ollama pull llama3.1:70b           # si tienes hardware serio

# 2. Jarvis y dependencias de voz, memoria y web
pip install -e ".[voice,memory,web,system]"
# Para usarlo desde el celular añade: pip install -e ".[server]"  (web local)
# o: pip install -e ".[telegram]"                                    (desde cualquier parte)

# 3. Voz en español para Piper (elige una de VOICES.md de piper)
mkdir -p ~/.jarvis/voices
curl -L -o ~/.jarvis/voices/es_ES-carlfm-x_low.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/carlfm/x_low/es_ES-carlfm-x_low.onnx
curl -L -o ~/.jarvis/voices/es_ES-carlfm-x_low.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/carlfm/x_low/es_ES-carlfm-x_low.onnx.json

# 4. Prueba sin micrófono primero
jarvis chat
```

## Uso

```bash
jarvis chat            # modo texto (ideal para empezar y depurar)
jarvis voice           # modo voz completo: habla y escucha
jarvis ingest ~/notas  # indexa tus documentos para que los conozca
jarvis serve           # 📱 app web para tu celular (misma red WiFi)
jarvis telegram        # 🌍 bot de Telegram (desde cualquier parte)
pytest                 # tests del núcleo (sin hardware)
```

## 📱 Jarvis en tu celular

Jarvis necesita una máquina donde vivir (tu PC, una laptop vieja o una Raspberry Pi):
ahí corren Ollama, Whisper y Piper. El celular es su ventana.

### Opción A — App web (misma red WiFi)

```bash
pip install -e ".[server]"
jarvis serve
# → Te muestra la IP, por ejemplo: http://192.168.1.42:8000
```

1. Conecta el celular a la **misma WiFi** que esa máquina
2. Abre `http://<esa-ip>:8000` en el navegador del celular
3. "Añadir a pantalla de inicio" → tienes a Jarvis como app, con chat y notas de voz 🎤

El servidor **solo escucha en tu red local** (no abre puertos a internet).
El botón 🎤 graba con la app nativa del teléfono porque los navegadores exigen HTTPS
para el micrófono en vivo por HTTP; si quieres micro en tiempo real, sirve la página
con HTTPS (mkcert/Caddy).

### Opción B — Bot de Telegram (desde cualquier parte)

```bash
pip install -e ".[telegram]"
# 1. Habla con @BotFather en Telegram → /newbot → guarda el token
# 2. Exporta el token y arranca:
export JARVIS_TELEGRAM_TOKEN="123456:ABC-tu-token"
jarvis telegram
```

Jarvis responde a tus mensajes y notas de voz desde cualquier red, y te contesta
con texto y audio. Ideal si quieres que el PC quede en casa encendido y Jarvis
te acompañe fuera.

> Los recordatorios se anuncian por los altavoces de la máquina donde corre Jarvis
> (y por consola). En una versión futura llegarán también como notificación al celular.

Prueba en modo texto: *«¿qué hora es?», «recuérdame llamar a mamá en 30 minutos»,
«busca en la web el precio del bitcoin», «ejecuta este cálculo…», «busca en mis
documentos la fecha del contrato»*.

Los recordatorios vencidos se anuncian solos por voz, aunque estés en medio de otra
conversación.

## Configuración

Edita `config.yaml` (o `~/.jarvis/config.yaml`) para cambiar modelo, voz, umbrales
de micrófono y la personalidad de Jarvis. Todo lo que Jarvis puede tocar en tu disco
queda confinado a `~/.jarvis/workspace`.

## Arquitectura del código

```
jarvis/
├── brain/        # llm.py (cliente Ollama) · agent.py (bucle de tool-calling)
├── audio/        # listener.py (VAD) · stt.py (Whisper) · tts.py (Piper)
├── memory/       # store.py (SQLite) · vector.py (ChromaDB RAG)
├── skills/       # base.py (registro) + web, code, files, reminders, system, documents
├── cli.py        # modo texto
├── voice_mode.py # modo voz
└── __main__.py   # entrada: chat | voice | ingest
```

Añadir una habilidad nueva = una clase con `name`, `description`, `parameters` y
`run()`, registrada en `runtime.py`. El LLM la descubrirá solo.

## Roadmap sugerido

- [ ] Wake word «Jarvis» con [openWakeWord](https://github.com/dscripka/openWakeWord)
- [ ] Streaming de TTS por frases (respuesta más inmediata)
- [ ] Conectores de apps (calendario, correo, Home Assistant) como skills
- [ ] Voz clonada propia con [Piper training](https://github.com/rhasspy/piper/blob/master/TRAINING.md)

## Notas de hardware

- **8 GB RAM**: `llama3.1:8b` cuantizado va fluido en CPU; mejor con GPU.
- **Whisper**: `tiny`/`base` para máquinas modestas, `small` como equilibrio (config).
- Sin GPU todo funciona en CPU; la primera respuesta puede tardar unos segundos.
