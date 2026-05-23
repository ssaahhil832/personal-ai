import time

from fastapi import APIRouter, Request
from app.models.schemas import SystemStatus
from app.config import config
from app.core.ai_orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/system", tags=["system"])
_start_time = time.time()


@router.get("/status", response_model=SystemStatus)
async def system_status(request: Request):
    orchestrator: AIOrchestrator = getattr(request.app.state, "orchestrator", None)
    llm_ok = False
    if orchestrator and orchestrator.llm:
        llm_ok = await orchestrator.llm.is_available()

    return SystemStatus(
        app_name=config.app_name,
        version=config.version,
        status="running",
        llm_connected=llm_ok,
        stt_ready=orchestrator and orchestrator.stt is not None,
        tts_ready=orchestrator and orchestrator.tts is not None,
        memory_enabled=config.memory_enabled,
        uptime_seconds=time.time() - _start_time,
    )


@router.post("/shutdown")
async def shutdown(request: Request):
    orchestrator: AIOrchestrator = getattr(request.app.state, "orchestrator", None)
    if orchestrator:
        orchestrator.stop_voice_loop()
    return {"status": "shutting_down"}


@router.get("/health")
async def health():
    return {"status": "healthy", "uptime": time.time() - _start_time}
