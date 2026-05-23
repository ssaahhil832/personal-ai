# AURA — AI Unified Response Assistant

A production-grade AI desktop assistant for Windows 10/11. Understands natural language, controls applications, automates workflows, and learns your habits.

## Quick Start

```powershell
# 1. Setup
.\scripts\setup.ps1

# 2. Activate virtual environment
.\backend\.venv\Scripts\activate

# 3. Start AURA
python -m app.main
```

Open http://localhost:8742/docs for the API explorer.

## Architecture

```
frontend/  → Electron + React + TailwindCSS (floating UI)
backend/   → Python + FastAPI + Ollama + Whisper + PyAutoGUI
```

## Features

- **Voice Input**: Speak commands, transcribed by Whisper
- **AI Understanding**: Intent parsing via local LLM (Ollama)
- **Windows Automation**: Launch apps, manage windows, control system
- **Browser Control**: Navigate, search, interact via Playwright
- **Memory System**: Learns preferences, remembers workflows
- **Safety Layer**: Risk detection, confirmation for destructive actions
- **Dark UI**: Futuristic glass-morphism floating interface

## Example Commands

```
"Open Chrome"
"Search YouTube for AI startups"
"Open VS Code and run my project"
"Create a folder called Internship"
"Open Spotify and play lofi music"
"What's my screen resolution?"
"Lock my computer"
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | React, Electron, TailwindCSS |
| AI | Ollama (local) / OpenAI (cloud) |
| Speech | faster-whisper, pyttsx3 |
| Automation | PyAutoGUI, Playwright, pygetwindow |
| Database | SQLite (WAL mode) |
| Transport | REST API, WebSocket |

## License

MIT
