from typing import Optional

from app.models.entities import Intention
from app.services.llm.base import BaseLLMProvider
from app.services.memory.memory_manager import MemoryManager
from app.core.command_parser import CommandParser
from app.utils.logger import aura_logger

SYSTEM_PROMPT = """You are AURA, an AI Windows assistant. Parse the user's command into a structured intent.

Output ONLY valid JSON with this exact structure:
{
    "action": "the main action (open, close, search, create, delete, execute, play, type, click, scroll, screenshot, email, message, notify, remind, or unknown)",
    "target": "the target application, file, or object",
    "params": {"key": "value"},
    "requires_confirmation": false,
    "risk_score": 0.0,
    "reasoning": "brief explanation"
}

Rules:
- For opening apps, target should be the app name
- For search, target is the search engine, params has "query"
- For creation, params has "type" and "name"
- risk_score 0.0-0.3 for safe, 0.3-0.7 for moderate, 0.7-1.0 for dangerous
- requires_confirmation for destructive actions (delete, shutdown, format)
- Be precise and concise."""


class IntentEngine:
    def __init__(
        self,
        llm_provider: Optional[BaseLLMProvider] = None,
        memory_manager: Optional[MemoryManager] = None,
    ):
        self.llm = llm_provider
        self.memory = memory_manager
        self.parser = CommandParser()
        self.logger = aura_logger

    async def resolve(self, text: str) -> Intention:
        self.logger.info(f"Resolving intent: {text}")

        plan = self.parser.parse(text)
        intention = Intention(
            action=plan["action"],
            target=plan["target"],
            params=plan.get("params", {}),
            confidence=plan["confidence"],
        )

        if self.llm and plan["confidence"] < 0.7:
            self.logger.debug("Low confidence, using LLM for intent resolution")
            intention = await self._resolve_with_llm(text)
            if not intention:
                intention = Intention(
                    action=plan["action"],
                    target=plan["target"],
                    params=plan.get("params", {}),
                    confidence=plan["confidence"],
                )

        if self.memory:
            await self._enrich_with_memory(intention, text)

        intention.risk_score = self._calculate_risk(intention)
        intention.requires_confirmation = (
            intention.risk_score > 0.6 or self.parser.is_destructive(intention.action)
        )

        self.logger.info(f"Resolved intention: action={intention.action}, target={intention.target}, risk={intention.risk_score:.2f}")
        return intention

    async def _resolve_with_llm(self, text: str) -> Optional[Intention]:
        try:
            result = await self.llm.chat_completion(
                system_prompt=SYSTEM_PROMPT,
                user_message=text,
                response_format={"type": "json_object"},
            )
            data = result.get("parsed", {})
            if data.get("action"):
                return Intention(
                    action=data["action"],
                    target=data.get("target"),
                    params=data.get("params", {}),
                    confidence=0.9,
                    risk_score=data.get("risk_score", 0.0),
                    requires_confirmation=data.get("requires_confirmation", False),
                )
        except Exception as e:
            self.logger.error(f"LLM intent resolution failed: {e}")
        return None

    async def _enrich_with_memory(self, intention: Intention, text: str):
        try:
            memories = await self.memory.search(text, top_k=3)
            for mem in memories:
                if mem.get("category") == "app_preference" and intention.action == "open":
                    if not intention.target:
                        intention.target = mem.get("value")
                    intention.params["method"] = mem.get("value")

            workflows = await self.memory.find_matching_workflows(text)
            if workflows:
                intention.params["workflow"] = workflows[0]
                intention.sub_actions = workflows[0].get("steps", [])
        except Exception as e:
            self.logger.debug(f"Memory enrichment failed: {e}")

    def _calculate_risk(self, intention: Intention) -> float:
        high_risk_actions = {"delete", "shutdown", "restart", "format", "lock"}
        medium_risk_actions = {"execute", "email", "message", "type", "click"}

        if intention.action in high_risk_actions:
            return 0.85
        if intention.action in medium_risk_actions:
            return 0.45
        return 0.1
