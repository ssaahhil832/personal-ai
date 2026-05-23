import json
from typing import Optional, Any

import httpx

from app.services.llm.base import BaseLLMProvider
from app.config import config
from app.utils.logger import aura_logger


class OllamaProvider(BaseLLMProvider):
    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = (base_url or config.llm_base_url).rstrip("/")
        self.model = model or config.llm_model
        self.client = httpx.AsyncClient(timeout=60.0)
        self.logger = aura_logger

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
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
            "stream": False,
        }

        if response_format and response_format.get("type") == "json_object":
            payload["format"] = "json"

        try:
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

            content = data.get("message", {}).get("content", "")

            result = {
                "text": content,
                "model": self.model,
                "usage": data.get("eval_count", 0),
            }

            if payload.get("format") == "json":
                try:
                    result["parsed"] = json.loads(content)
                except json.JSONDecodeError:
                    result["parsed"] = {}

            return result

        except httpx.RequestError as e:
            self.logger.error(f"Ollama request failed: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Ollama error: {e}")
            raise

    async def is_available(self) -> bool:
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception:
            return False

    async def get_model_info(self) -> dict:
        try:
            response = await self.client.post(
                f"{self.base_url}/api/show",
                json={"name": self.model},
            )
            if response.status_code == 200:
                return response.json()
            return {"error": "Model not found"}
        except Exception as e:
            return {"error": str(e)}

    async def list_models(self) -> list[dict]:
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            if response.status_code == 200:
                return response.json().get("models", [])
            return []
        except Exception as e:
            self.logger.error(f"Failed to list models: {e}")
            return []

    async def pull_model(self, model_name: str) -> bool:
        try:
            response = await self.client.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name},
                timeout=None,
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Failed to pull model {model_name}: {e}")
            return False

    async def close(self):
        await self.client.aclose()
