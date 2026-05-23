from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime


@dataclass
class Command:
    id: str
    text: str
    intent: Optional[str] = None
    status: str = "pending"
    execution_plan: Optional[Any] = None
    result: Optional[str] = None
    duration_ms: Optional[float] = None
    risk_level: str = "low"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None


@dataclass
class Intention:
    action: str
    target: Optional[str] = None
    params: dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    risk_score: float = 0.0
    requires_confirmation: bool = False
    sub_actions: list[dict] = field(default_factory=list)


@dataclass
class ExecutionPlan:
    command_id: str
    steps: list[dict]
    total_steps: int
    current_step: int = 0
    status: str = "pending"
    risk_level: str = "low"


@dataclass
class MemoryEntry:
    key: str
    value: str
    category: str = "general"
    confidence: float = 1.0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Workflow:
    id: str
    name: str
    description: Optional[str] = None
    steps: list[dict] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)
    usage_count: int = 0
    last_used_at: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class AppInfo:
    id: str
    name: str
    path: Optional[str] = None
    category: str = "other"
    aliases: list[str] = field(default_factory=list)
    launch_count: int = 0
