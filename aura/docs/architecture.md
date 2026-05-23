# AURA Architecture — AI Unified Response Assistant

## System Overview

AURA is a modular, event-driven AI desktop assistant for Windows 10/11. It processes natural language commands through a pipeline of intent resolution, safety checking, execution planning, and automation. The system is designed for local-first operation with a local LLM (Ollama) while supporting cloud AI fallback (OpenAI).

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface (Electron)                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Chat    │  │ History  │  │Workflows │  │ Settings │   │
│  └────┬─────┘  └──────────┘  └──────────┘  └──────────┘   │
│       │                                                     │
│  ┌────▼─────┐            ┌──────────────┐                  │
│  │  Input   │────WebSocket/HTTP─────►   │  FastAPI        │
│  │  (TTS)   │◄────WebSocket/HTTP─────   │  Backend        │
│  └──────────┘                            └──────┬──────────┘
└──────────────────────────────────────────────────┼──────────┘
                                                    │
┌──────────────────────────────────────────────────┼──────────┐
│                     Backend (Python/FastAPI)      │          │
│                                                    ▼          │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │                 API Layer (REST + WebSocket)             │  │
│  │  /api/chat  /api/voice  /api/automation  /api/memory   │  │
│  │  /api/workflows  /api/system  /ws                       │  │
│  └────────────────────────┬────────────────────────────────┘  │
│                           │                                    │
│  ┌────────────────────────▼────────────────────────────────┐  │
│  │                 AI Orchestrator                          │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐     │  │
│  │  │ Command  │─►│ Intent   │─►│ Execution        │     │  │
│  │  │ Parser   │  │ Engine   │  │ Planner          │     │  │
│  │  └──────────┘  └────┬─────┘  └────────┬─────────┘     │  │
│  │                     │                  │               │  │
│  │              ┌──────▼──────┐    ┌──────▼──────┐       │  │
│  │              │  LLM (AI)   │    │  Safety     │       │  │
│  │              │  Provider   │    │  Checker    │       │  │
│  │              └──────┬──────┘    └─────────────┘       │  │
│  └─────────────────────┼─────────────────────────────────┘  │
│                        │                                     │
│  ┌─────────────────────▼─────────────────────────────────┐  │
│  │                 Service Layer                          │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌───────┐ │  │
│  │  │Windows   │  │ Browser  │  │ Memory   │  │ Voice │ │  │
│  │  │Automation│  │Automation│  │ Manager  │  │STT/TTS│ │  │
│  │  └──────────┘  └──────────┘  └──────────┘  └───────┘ │  │
│  └─────────────────────┬─────────────────────────────────┘  │
│                        │                                     │
│  ┌─────────────────────▼─────────────────────────────────┐  │
│  │              Data Layer                                │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────────┐    │  │
│  │  │  SQLite  │  │  Vector  │  │  Config/Env      │    │  │
│  │  │  (WAL)   │  │  Memory  │  │  (.env)          │    │  │
│  │  └──────────┘  └──────────┘  └──────────────────┘    │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

## Core Pipeline

### Command Processing Flow

```
User Input → Command Parser → Intent Engine (LLM) → Safety Checker
→ Execution Planner → Automation Services → Result → Response
                         │
                    Memory Store ←─────────────┘
```

1. **Input**: Text from chat, voice (STT), or WebSocket
2. **Parse**: Extract action, target, params via regex + LLM
3. **Resolve**: Understand intent, enrich with memory context
4. **Safety Check**: Risk scoring, destructive action detection
5. **Plan**: Generate multi-step execution plan
6. **Execute**: Run steps via automation services
7. **Learn**: Store results, patterns, preferences in memory
8. **Respond**: Return result + speak (TTS)

### Voice Pipeline

```
Microphone → VAD → STT (Whisper) → Text → Command Pipeline → TTS (pyttsx3) → Speaker
```

## Architecture Decisions

### Why FastAPI instead of Flask?
- Native async support for concurrent voice/automation
- WebSocket support built-in
- Automatic OpenAPI docs (Swagger UI)
- Pydantic validation for all schemas
- Better performance with ASGI (uvicorn)

### Why Local LLM First (Ollama)?
- Privacy — all data stays on machine
- Zero API costs
- Offline capability
- Low latency (no network round trips)
- Plugin architecture allows swapping to OpenAI with one config change

### Local LLM Architecture
```
AURA_LLM_PROVIDER=ollama → OllamaProvider → Ollama API (localhost:11434)
AURA_LLM_PROVIDER=openai → OpenAIProvider → OpenAI API
```

### Why SQLite with WAL mode?
- Zero configuration — no server setup
- WAL mode allows concurrent reads/writes
- Single file — easy backup and portability
- Future upgrade path to PostgreSQL via adapter pattern

### Why Electron for Frontend?
- True desktop integration (system tray, always-on-top)
- Native Windows APIs via IPC
- Full CSS/styling control for futuristic UI
- React for component architecture

## Security Architecture

### Risk Classification
```
Risk Score  | Level    | Behavior
0.0 - 0.3   | Low      | Execute immediately
0.3 - 0.6   | Moderate | Confirm with user
0.6 - 1.0   | High     | Block by default, require explicit confirm
```

### Destructive Actions (always require confirmation)
- File deletion
- System shutdown/restart
- Format operations
- Diskpart execution
- Registry editing

### Isolation
- Commands execute in user context (no escalation)
- Browser automation in separate Chromium instance
- Shell commands logged and bounded by timeout

## Database Schema

```sql
-- Commands: Complete history with execution results
commands (id, text, intent, status, execution_plan, result, 
          duration_ms, risk_level, created_at, completed_at)

-- Memory: Key-value preference store with confidence scoring
memory_preferences (id, key, value, category, confidence, 
                    created_at, updated_at)

-- Workflows: Reusable multi-step automation sequences
memory_workflows (id, name, description, steps, triggers, 
                  usage_count, last_used_at, created_at)

-- App Registry: Learned application locations and usage
app_registry (id, name, path, category, aliases, 
              launch_count, last_launched_at, created_at)

-- Automation Logs: Detailed step-by-step execution logs
automation_logs (id, command_id, action, target, status, 
                 error, duration_ms, created_at)

-- Sessions: Usage tracking
sessions (id, started_at, ended_at, command_count, metadata)
```

## Plugin Architecture

The service layer is built on abstract base classes, making it trivial to swap implementations:

```
BaseLLMProvider → OllamaProvider | OpenAIProvider
BaseSTT        → WhisperSTT | AzureSTT | GoogleSTT
BaseTTS        → pyttsx3 | AzureTTS | ElevenLabs
BaseMemory     → SQLiteMemory | PostgreSQLMemory | RedisMemory
BaseAutomation → PyAutoGUI | Win32API | COM Automation
```

## Performance Optimizations

1. **Async Everywhere**: All I/O-bound operations (API calls, automation, file I/O) use asyncio
2. **Persistence Connection Pooling**: SQLite with WAL + thread-local connections
3. **Lazy Loading**: LLM, STT, and browser modules loaded on first use
4. **Vector Memory**: Optional in-memory FAISS-like index for fast recall
5. **Caching**: LLM responses cached for repeated commands
6. **Batched Execution**: Multi-step plans execute without intermediate UI updates

## Windows-Specific Engineering

1. **Subprocess Management**: All shell commands bounded by timeout, killed on parent exit
2. **Window Management**: pygetwindow for enumeration, activation, and closure
3. **Notification System**: PowerShell toast notifications (native Windows 10/11)
4. **Volume Control**: pycaw for Windows Core Audio API
5. **Keyboard/Mouse**: PyAutoGUI with failsafe enabled (move mouse to corner to abort)
6. **File System**: Path resolution with environment variable expansion
7. **Startup**: Registry-less, portable — run from anywhere
