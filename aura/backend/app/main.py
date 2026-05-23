import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import config
from app.core.ai_orchestrator import AIOrchestrator
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.groq_provider import GroqProvider
from app.services.memory.memory_manager import MemoryManager
from app.services.automation.windows_automation import WindowsAutomation
from app.services.automation.browser_automation import BrowserAutomation
from app.services.safety.safety_checker import SafetyChecker
from app.services.voice.stt import STTService
from app.services.voice.tts import TTSService
from app.api.routes import (
    voice_router, automation_router, memory_router,
    workflow_router, system_router, chat_router,
)
from app.api.websocket import websocket_handler as ws_handler
from app.utils.logger import aura_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    aura_logger.info(f"{config.app_name} v{config.version} starting...")
    aura_logger.info(f"Environment: {config.environment}, Debug: {config.debug}")
    aura_logger.info(f"LLM Provider: {config.llm_provider}, Model: {config.llm_model}")

    llm_provider = None
    if config.llm_provider == "ollama":
        try:
            llm_provider = OllamaProvider()
            available = await llm_provider.is_available()
            if available:
                aura_logger.info(f"Ollama connected: {config.llm_base_url}")
            else:
                aura_logger.warning(f"Ollama not available at {config.llm_base_url}")
        except Exception as e:
            aura_logger.warning(f"Failed to initialize Ollama: {e}")
    elif config.llm_provider == "openai" and config.openai_api_key:
        try:
            llm_provider = OpenAIProvider()
            aura_logger.info("OpenAI provider initialized")
        except Exception as e:
            aura_logger.warning(f"Failed to initialize OpenAI: {e}")
    elif config.llm_provider == "groq" and config.groq_api_key:
        try:
            llm_provider = GroqProvider()
            aura_logger.info(f"Groq provider initialized (model: {config.groq_model})")
        except Exception as e:
            aura_logger.warning(f"Failed to initialize Groq: {e}")

    memory_manager = MemoryManager() if config.memory_enabled else None
    windows_auto = WindowsAutomation()
    browser_auto = BrowserAutomation(config.browser_type)
    safety = SafetyChecker()

    stt_service = None
    try:
        stt_service = STTService(model_name=config.stt_model, device=config.stt_device)
        aura_logger.info("STT service initialized")
    except Exception as e:
        aura_logger.warning(f"STT initialization failed (non-critical): {e}")

    tts_service = None
    try:
        tts_service = TTSService(engine=config.tts_engine)
        aura_logger.info("TTS service initialized")
    except Exception as e:
        aura_logger.warning(f"TTS initialization failed (non-critical): {e}")

    orchestrator = AIOrchestrator(
        llm_provider=llm_provider,
        memory_manager=memory_manager,
        windows_automation=windows_auto,
        browser_automation=browser_auto,
        safety_checker=safety,
        stt_service=stt_service,
        tts_service=tts_service,
    )

    app.state.orchestrator = orchestrator
    app.state.llm = llm_provider
    app.state.memory = memory_manager

    aura_logger.info(f"{config.app_name} ready on {config.host}:{config.port}")

    yield

    aura_logger.info(f"{config.app_name} shutting down...")
    orchestrator.stop_voice_loop()
    if browser_auto:
        await browser_auto.close()
    if llm_provider and hasattr(llm_provider, "close"):
        await llm_provider.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title=config.app_name,
        version=config.version,
        description="AI Unified Response Assistant - Windows Desktop Automation Agent",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(voice_router)
    app.include_router(automation_router)
    app.include_router(memory_router)
    app.include_router(workflow_router)
    app.include_router(system_router)
    app.include_router(chat_router)

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await ws_handler(websocket)

    @app.get("/")
    async def root():
        return {
            "app": config.app_name,
            "version": config.version,
            "status": "running",
            "docs": "/docs",
        }

    return app


app = create_app()


def main():
    uvicorn.run(
        "app.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        workers=config.workers,
        log_level=config.log_level.lower(),
    )


if __name__ == "__main__":
    main()
