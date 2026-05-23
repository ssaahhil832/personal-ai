from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class CommandRequest(BaseModel):
    text: str
    session_id: Optional[str] = None
    require_confirmation: bool = True


class CommandResponse(BaseModel):
    id: str
    text: str
    intent: Optional[str] = None
    status: str
    execution_plan: Optional[Any] = None
    result: Optional[str] = None
    duration_ms: Optional[float] = None
    risk_level: str = "low"
    requires_confirmation: bool = False
    confirmation_message: Optional[str] = None
    created_at: str


class VoiceCommand(BaseModel):
    audio_data: Optional[str] = None
    session_id: Optional[str] = None


class AutomationAction(BaseModel):
    action: str
    target: Optional[str] = None
    params: dict[str, Any] = Field(default_factory=dict)


class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    steps: list[AutomationAction]
    triggers: Optional[list[str]] = None


class PreferenceCreate(BaseModel):
    key: str
    value: str
    category: str = "general"
    confidence: float = 1.0


class AppRegistration(BaseModel):
    name: str
    path: Optional[str] = None
    category: str = "other"
    aliases: Optional[list[str]] = None


class WebSocketMessage(BaseModel):
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class SystemStatus(BaseModel):
    app_name: str = "AURA"
    version: str = "0.1.0"
    status: str = "running"
    llm_connected: bool = False
    stt_ready: bool = False
    tts_ready: bool = False
    memory_enabled: bool = True
    uptime_seconds: float = 0.0
