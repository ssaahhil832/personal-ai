from fastapi import APIRouter, HTTPException, UploadFile, File, Request
from app.models.schemas import VoiceCommand
from app.core.ai_orchestrator import AIOrchestrator

router = APIRouter(prefix="/api/voice", tags=["voice"])


def _get_orch(request: Request) -> AIOrchestrator:
    return request.app.state.orchestrator


@router.post("/transcribe")
async def transcribe_audio(request: Request, file: UploadFile = File(...)):
    orchestrator = _get_orch(request)
    if not orchestrator.stt:
        raise HTTPException(503, "STT service not available")
    audio_data = await file.read()
    text = await orchestrator.stt.transcribe(audio_data)
    if not text:
        raise HTTPException(400, "Could not transcribe audio")
    return {"text": text, "confidence": 0.9}


@router.post("/command")
async def voice_command(request: Request, cmd: VoiceCommand):
    orchestrator = _get_orch(request)
    if cmd.audio_data:
        import base64
        audio_bytes = base64.b64decode(cmd.audio_data)
        result = await orchestrator.process_voice_command(audio_bytes, cmd.session_id)
    else:
        raise HTTPException(400, "No audio data provided")
    return result


@router.post("/speak")
async def speak_text(request: Request, text: str):
    orchestrator = _get_orch(request)
    if not orchestrator.tts:
        raise HTTPException(503, "TTS service not available")
    await orchestrator.tts.speak(text)
    return {"status": "spoken"}


@router.get("/status")
async def voice_status(request: Request):
    orchestrator = _get_orch(request)
    return {
        "stt_ready": orchestrator.stt is not None,
        "tts_ready": orchestrator.tts is not None,
        "listening": orchestrator._listening,
    }
