# AURA Development Roadmap

## Phase 1: MVP (Week 1-2) — Backend Core ✓

### Week 1 — Foundation
- [x] Project structure and configuration system
- [x] Database schema and migration system
- [x] Logging infrastructure (file + console)
- [x] Error handling and retry decorators
- [x] Command parser (regex-based intent extraction)
- [x] FastAPI application with all route stubs
- [x] WebSocket connection manager

### Week 1.5 — Core AI Pipeline
- [x] Intent engine (regex + LLM fallback)
- [x] Execution planner (multi-step generation)
- [x] AI Orchestrator (end-to-end command processing)
- [x] LLM provider abstraction (Ollama + OpenAI)
- [x] Safety checker (risk scoring + destructive detection)
- [x] Windows automation service (launch, close, execute)
- [x] File operations service (create, delete, search)

### Week 2 — Voice & Memory
- [x] STT service (Whisper/faster-whisper integration)
- [x] TTS service (pyttsx3)
- [x] Voice activity detection (VAD)
- [x] Memory manager (preferences, history, stats)
- [x] Vector memory (semantic search)
- [x] Workflow memory (learned patterns)

## Phase 2: Frontend (Week 3)

### Week 3 — Desktop UI
- [ ] Electron shell with system tray
- [ ] Floating glass-morphism UI
- [ ] Chat interface with command history
- [ ] Voice input button (browser SpeechRecognition)
- [ ] Real-time status indicators (connection, LLM, STT)
- [ ] Command execution logs viewer
- [ ] Keyboard shortcut (Alt+Space) to toggle
- [ ] Dark theme with aura glow effects

## Phase 3: Automation Expansion (Week 4)

### Week 4 — Browser & Advanced Automation
- [ ] Playwright browser automation (Chrome/Edge)
- [ ] Form filling and web interaction
- [ ] Tab management (open, close, list)
- [ ] YouTube control (search, play, pause)
- [ ] Login workflow automation
- [ ] Multi-monitor support
- [ ] High-DPI display handling
- [ ] OCR-based UI interaction (locate elements on screen)

## Phase 4: Intelligence (Week 5)

### Week 5 — Learning & Context
- [ ] User behavior learning (frequent workflows)
- [ ] Context-aware suggestions
- [ ] Multi-turn conversations (maintain context)
- [ ] Workflow auto-discovery
- [ ] Smart app location (learn where apps are installed)
- [ ] Preference learning (app, voice, behavior)
- [ ] Command completion based on history

## Phase 5: Production Hardening (Week 6)

### Week 6 — Polish & Performance
- [ ] Comprehensive error recovery
- [ ] Operation timeouts with graceful fallback
- [ ] Performance profiling and optimization
- [ ] Memory usage optimization
- [ ] Startup time optimization (lazy loading)
- [ ] Crash reporting
- [ ] Auto-update mechanism
- [ ] Windows installer (NSIS/Inno Setup)

## Phase 6: Advanced Features (Month 2+)

### Multi-Agent Architecture
- [ ] Specialized sub-agents (browser, files, media, system)
- [ ] Agent orchestration and task delegation
- [ ] Parallel task execution
- [ ] Agent communication protocol

### Advanced Memory
- [ ] PostgreSQL migration path
- [ ] Redis caching layer
- [ ] Persistent vector database (Chroma/Qdrant)
- [ ] Long-term episodic memory
- [ ] User persona modeling

### Plugin System
- [ ] Plugin SDK and API
- [ ] Hot-reloadable plugins
- [ ] Community plugin registry
- [ ] Custom skill definitions

### Cloud Sync
- [ ] Cross-device memory sync
- [ ] Cloud backup of preferences
- [ ] Remote command execution (from phone)
- [ ] Web-based companion app

## Monetization Opportunities

1. **Premium Plugins**: Professional automation pack (Excel, Outlook, Photoshop)
2. **Business Tier**: Team deployment, shared workflows, compliance logging
3. **Cloud Memory Sync**: $5/mo for cross-device preferences and history
4. **Custom Skills Marketplace**: Community-shared automation workflows
5. **Enterprise**: SSO integration, audit trails, policy controls
6. **API Access**: Headless automation API for business use
7. **Training/AutoML**: Custom model fine-tuning for specific domains

## Technical Debt Prevention

- 100% typed Python (mypy strict mode)
- Every service has abstract base → mockable for tests
- Logging at every boundary (input → output)
- Graceful degradation (no hard dependencies)
- Feature flags for experimental features
- Semantic versioning from day one



## MVP Scope Summary

### What's in MVP
- Text command processing (type and execute)
- App launching and closing
- Web search via browser
- File/folder creation
- Command history
- Basic safety (confirmation for destructive)
- 10 essential Windows app integrations
- REST API + WebSocket
- SQLite persistence
- Configuration via .env

### What's NOT in MVP (Phase 2+)
- Voice wake word ("Hey AURA")
- Multi-turn conversations
- Complex workflow auto-learning
- Plugin system
- Cloud sync
- Screen OCR
- Advanced browser automation (forms, logins)
- System tray icon customization
- Auto-update
- Installer
