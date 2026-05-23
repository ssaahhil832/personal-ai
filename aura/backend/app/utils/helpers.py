import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


def generate_id() -> str:
    return uuid.uuid4().hex[:16]


def timestamp() -> str:
    return datetime.now().isoformat()


def safe_json_loads(data: str, default: Optional[Any] = None) -> Any:
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return default or {}


def safe_json_dumps(data: Any, **kwargs) -> str:
    return json.dumps(data, default=str, **kwargs)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def truncate_text(text: str, max_length: int = 200) -> str:
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def normalize_command(text: str) -> str:
    return text.lower().strip().rstrip(".!")
