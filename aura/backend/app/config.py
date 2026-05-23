import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv


load_dotenv()


@dataclass
class AppConfig:
    app_name: str = "AURA"
    version: str = "0.1.0"
    debug: bool = False
    environment: str = "development"

    # Paths
    base_dir: Path = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    data_dir: Path = field(init=False)
    logs_dir: Path = field(init=False)
    db_dir: Path = field(init=False)
    workflows_dir: Path = field(init=False)
    profiles_dir: Path = field(init=False)

    # Server
    host: str = "127.0.0.1"
    port: int = 8742
    workers: int = 1

    # LLM
    llm_provider: str = "ollama"
    llm_model: str = "llama3"
    llm_base_url: str = "http://127.0.0.1:11434"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"

    # Groq (free alternative to OpenAI)
    groq_api_key: Optional[str] = None
    groq_model: str = "llama3-8b-8192"

    # Voice
    stt_model: str = "base"
    stt_device: str = "cpu"
    tts_engine: str = "pyttsx3"
    voice_wake_word: str = "aura"
    voice_listen_timeout: float = 5.0
    voice_phrase_limit: float = 10.0

    # Automation
    browser_type: str = "chromium"
    automation_timeout: int = 10
    max_retries: int = 3
    confirm_destructive: bool = True

    # Memory
    memory_enabled: bool = True
    memory_vector_dim: int = 384
    memory_top_k: int = 5
    max_history: int = 100

    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s"

    def __post_init__(self):
        self.data_dir = self.base_dir / "data"
        self.logs_dir = self.data_dir / "logs"
        self.db_dir = self.data_dir / "db"
        self.workflows_dir = self.data_dir / "workflows"
        self.profiles_dir = self.data_dir / "profiles"
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in [self.data_dir, self.logs_dir, self.db_dir, self.workflows_dir, self.profiles_dir]:
            d.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            debug=os.getenv("AURA_DEBUG", "false").lower() == "true",
            environment=os.getenv("AURA_ENV", "development"),
            host=os.getenv("AURA_HOST", "127.0.0.1"),
            port=int(os.getenv("AURA_PORT", "8742")),
            llm_provider=os.getenv("AURA_LLM_PROVIDER", "ollama"),
            llm_model=os.getenv("AURA_LLM_MODEL", "llama3"),
            llm_base_url=os.getenv("AURA_LLM_BASE_URL", "http://127.0.0.1:11434"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            groq_api_key=os.getenv("GROQ_API_KEY"),
            groq_model=os.getenv("GROQ_MODEL", "llama3-8b-8192"),
            stt_model=os.getenv("AURA_STT_MODEL", "base"),
            stt_device=os.getenv("AURA_STT_DEVICE", "cpu"),
            tts_engine=os.getenv("AURA_TTS_ENGINE", "pyttsx3"),
            browser_type=os.getenv("AURA_BROWSER", "chromium"),
            log_level=os.getenv("AURA_LOG_LEVEL", "INFO"),
            memory_enabled=os.getenv("AURA_MEMORY_ENABLED", "true").lower() == "true",
        )


config = AppConfig.from_env()
