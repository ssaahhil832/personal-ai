import json
from typing import Optional, Any

import httpx

from app.services.llm.base import BaseLLMProvider
from app.config import config
from app.utils.logger import aura_logger


GROQ_BASE_URL = "https://api.groq.com/openai/v1"
FREE_MODELS = [
    "llama3-8b-8192",
    "llama3-70b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
    "gemma-7b-it",
    "llama-3.1-8b-instant",
]


class GroqProvider(BaseLLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or config.groq_api_key
        self.model = model or config.groq_model
        self.base_url = GROQ_BASE_URL
        self.client = httpx.AsyncClient(timeout=60.0)
        self.logger = aura_logger

        if not self.api_key:
            self.logger.warning("No Groq API key configured. Get one free at https://console.groq.com/keys")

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

            if response.status_code == 401:
                self.logger.error("Groq auth failed — invalid API key")
                raise PermissionError("Invalid Groq API key. Get one at https://console.groq.com/keys")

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
            self.logger.error(f"Groq API error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            self.logger.error(f"Groq request failed: {e}")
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

    async def list_models(self) -> list[dict]:
        try:
            response = await self.client.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            if response.status_code == 200:
                return response.json().get("data", [])
            return []
        except Exception as e:
            self.logger.error(f"Failed to list Groq models: {e}")
            return []

    async def close(self):
        await self.client.aclose()
