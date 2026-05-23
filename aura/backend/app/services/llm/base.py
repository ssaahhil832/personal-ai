from abc import ABC, abstractmethod
from typing import Optional, Any


class BaseLLMProvider(ABC):
    @abstractmethod
    async def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        response_format: Optional[dict] = None,
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        pass

    @abstractmethod
    async def get_model_info(self) -> dict:
        pass
