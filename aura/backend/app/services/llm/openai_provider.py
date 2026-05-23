import json
from typing import Optional, Any

import httpx

from app.services.llm.base import BaseLLMProvider
from app.config import config
from app.utils.logger import aura_logger


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or config.openai_api_key
        self.model = model or config.openai_model
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.client = httpx.AsyncClient(timeout=60.0)
        self.logger = aura_logger

        if not self.api_key:
            self.logger.warning("No OpenAI API key configured")

    async def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        response_format: Optional[dict] = None,
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format:
            payload["response_format"] = response_format

        try:
            response = await self.client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            choice = data.get("choices", [{}])[0]
            content = choice.get("message", {}).get("content", "")

            result = {
                "text": content,
                "model": self.model,
                "usage": data.get("usage", {}),
            }

            if response_format and response_format.get("type") == "json_object":
                try:
                    result["parsed"] = json.loads(content)
                except json.JSONDecodeError:
                    result["parsed"] = {}

            return result

        except httpx.HTTPStatusError as e:
            self.logger.error(f"OpenAI API error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            self.logger.error(f"OpenAI request failed: {e}")
            raise

    async def is_available(self) -> bool:
        if not self.api_key:
            return False
        try:
            response = await self.client.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            return response.status_code == 200
        except Exception:
            return False

    async def get_model_info(self) -> dict:
        try:
            response = await self.client.get(
                f"{self.base_url}/models/{self.model}",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            if response.status_code == 200:
                return response.json()
            return {"error": "Model not found"}
        except Exception as e:
            return {"error": str(e)}

    async def close(self):
        await self.client.aclose()
