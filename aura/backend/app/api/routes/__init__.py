from .voice import router as voice_router
from .automation import router as automation_router
from .memory import router as memory_router
from .workflow import router as workflow_router
from .system import router as system_router
from .chat import router as chat_router

__all__ = [
    "voice_router",
    "automation_router",
    "memory_router",
    "workflow_router",
    "system_router",
    "chat_router",
]
