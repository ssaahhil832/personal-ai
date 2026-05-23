import asyncio
import time
from typing import Optional, Any

from app.models.entities import Command, Intention, ExecutionPlan
from app.core.command_parser import CommandParser
from app.core.intent_engine import IntentEngine
from app.core.execution_planner import ExecutionPlanner
from app.services.llm.base import BaseLLMProvider
from app.services.memory.memory_manager import MemoryManager
from app.services.automation.windows_automation import WindowsAutomation
from app.services.automation.browser_automation import BrowserAutomation
from app.services.safety.safety_checker import SafetyChecker
from app.services.voice.stt import STTService
from app.services.voice.tts import TTSService
from app.models.database import db
from app.utils.helpers import generate_id, timestamp
from app.utils.logger import aura_logger


class AIOrchestrator:
    def __init__(
        self,
        llm_provider: Optional[BaseLLMProvider] = None,
        memory_manager: Optional[MemoryManager] = None,
        windows_automation: Optional[WindowsAutomation] = None,
        browser_automation: Optional[BrowserAutomation] = None,
        safety_checker: Optional[SafetyChecker] = None,
        stt_service: Optional[STTService] = None,
        tts_service: Optional[TTSService] = None,
    ):
        self.llm = llm_provider
        self.memory = memory_manager
        self.windows = windows_automation or WindowsAutomation()
        self.browser = browser_automation or BrowserAutomation()
        self.safety = safety_checker or SafetyChecker()
        self.stt = stt_service
        self.tts = tts_service

        self.parser = CommandParser()
        self.intent_engine = IntentEngine(llm_provider, memory_manager)
        self.planner = ExecutionPlanner()

        self.logger = aura_logger
        self._running = False
        self._listening = False

    async def process_text_command(self, text: str, session_id: Optional[str] = None, require_confirmation: bool = True) -> dict:
        start_time = time.perf_counter()
        command_id = generate_id()

        command = Command(id=command_id, text=text)
        self._save_command(command)

        self.logger.info(f"Processing command [{command_id}]: {text}")

        intention = await self.intent_engine.resolve(text)
        plan = await self.planner.create_plan(command, intention)

        command.intent = intention.action
        command.execution_plan = plan.steps
        command.risk_level = plan.risk_level
        self._update_command(command)

        if require_confirmation and intention.requires_confirmation:
            return {
                "id": command_id,
                "text": text,
                "intent": intention.action,
                "status": "awaiting_confirmation",
                "risk_level": plan.risk_level,
                "requires_confirmation": True,
                "confirmation_message": f"Are you sure you want to {intention.action} {intention.target or ''}? (Risk: {plan.risk_level})",
                "execution_plan": plan.steps,
                "duration_ms": (time.perf_counter() - start_time) * 1000,
                "created_at": command.created_at,
            }

        result = await self._execute_plan(plan, intention)
        command.status = "completed" if result.get("success") else "failed"
        command.result = result.get("summary", "")
        command.duration_ms = (time.perf_counter() - start_time) * 1000
        command.completed_at = timestamp()
        self._update_command(command)

        if self.memory:
            await self._learn_from_command(command, intention, result)

        return {
            "id": command_id,
            "text": text,
            "intent": intention.action,
            "status": command.status,
            "result": result.get("summary", ""),
            "execution_plan": plan.steps,
            "execution_logs": result.get("logs", []),
            "duration_ms": command.duration_ms,
            "risk_level": plan.risk_level,
            "requires_confirmation": False,
            "created_at": command.created_at,
        }

    async def process_voice_command(self, audio_data: bytes, session_id: Optional[str] = None) -> dict:
        if not self.stt:
            return {"error": "STT service not available", "status": "error"}

        text = await self.stt.transcribe(audio_data)
        if not text:
            return {"error": "Could not transcribe audio", "status": "error"}

        return await self.process_text_command(text, session_id)

    async def confirm_command(self, command_id: str) -> dict:
        command_data = db.fetch_one("SELECT * FROM commands WHERE id = ?", (command_id,))
        if not command_data:
            return {"error": "Command not found", "status": "error"}

        command = Command(
            id=command_data["id"],
            text=command_data["text"],
            intent=command_data["intent"],
            status="confirmed",
        )

        db.execute("UPDATE commands SET status = 'confirmed' WHERE id = ?", (command_id,))
        db.commit()

        intention = Intention(
            action=command.intent or "unknown",
            target="",
            params={},
            risk_score=0.75,
            requires_confirmation=False,
        )

        plan = await self.planner.create_plan(command, intention)
        result = await self._execute_plan(plan, intention)

        command.status = "completed" if result.get("success") else "failed"
        command.result = result.get("summary", "")
        command.completed_at = timestamp()
        self._update_command(command)

        return {
            "id": command_id,
            "status": command.status,
            "result": result.get("summary"),
            "execution_logs": result.get("logs", []),
        }

    async def _execute_plan(self, plan: ExecutionPlan, intention: Intention) -> dict:
        logs = []
        success = True
        summary_parts = []

        for step in plan.steps:
            step["status"] = "running"
            try:
                result = await self._execute_step(step, intention)
                step["status"] = "completed" if result.get("success") else "failed"
                step["result"] = result.get("message", "")
                logs.append(step.copy())
                if not result.get("success"):
                    success = False
                    summary_parts.append(f"Failed: {step['action']} - {result.get('message', 'unknown error')}")
                    break
                summary_parts.append(f"✓ {step['action']} {step.get('target', '')}")
            except Exception as e:
                step["status"] = "failed"
                step["result"] = str(e)
                logs.append(step.copy())
                success = False
                summary_parts.append(f"✗ {step['action']} failed: {e}")
                break

        return {
            "success": success,
            "summary": ". ".join(summary_parts),
            "logs": logs,
        }

    async def _execute_step(self, step: dict, intention: Intention) -> dict:
        action = step["action"]
        target = step.get("target")
        params = step.get("params", {})

        self.logger.info(f"Executing step: {action} target={target}")

        if action == "open":
            return await self.windows.launch_app(target or "")
        elif action == "close":
            return await self.windows.close_app(target or "")
        elif action == "open_browser":
            return await self.browser.launch()
        elif action == "navigate":
            return await self.browser.navigate(target or "")
        elif action == "search":
            return await self.browser.search(params.get("query", target or ""))
        elif action == "execute_command":
            return await self.windows.execute_command(target or "", params)
        elif action == "open_terminal":
            return await self.windows.launch_app("terminal")
        elif action == "create":
            return await self.windows.create_item(target or "", params.get("type", "folder"))
        elif action == "delete":
            return await self.windows.delete_item(target or "")
        elif action == "type_text":
            return await self.windows.type_text(target or "")
        elif action == "click":
            return await self.windows.click_at(params.get("x", 0), params.get("y", 0))
        elif action == "scroll":
            return await self.windows.scroll(params.get("direction", "down"), params.get("amount", 3))
        elif action == "screenshot":
            return await self.windows.take_screenshot(params.get("region", "full"))
        elif action == "play":
            return await self.windows.media_play(target or "")
        elif action == "set_volume":
            return await self.windows.set_volume(params)
        elif action == "show_notification":
            return await self.windows.show_notification(target or "", params.get("title", "AURA"))
        elif action == "lock_system":
            return await self.windows.lock_workstation()
        elif action == "shutdown_system":
            return await self.windows.shutdown()
        elif action in ("confirm_delete", "confirm_destructive"):
            return {"success": True, "message": "Confirmed"}
        elif action == "wait":
            await asyncio.sleep(params.get("seconds", 1))
            return {"success": True, "message": f"Waited {params.get('seconds', 1)}s"}
        elif action == "send_whatsapp":
            return await self.windows.send_whatsapp(target or "", params.get("message", ""))
        elif action == "compose_email":
            return await self.windows.compose_email(target or "", params.get("subject", ""), params.get("body", ""))
        elif action == "summarize_text":
            return {"success": True, "message": f"Summarized: {target[:100] if target else 'no text'}"}
        elif action == "read_clipboard":
            import pyperclip
            text = pyperclip.paste()
            return {"success": True, "message": f"Clipboard: {text[:100]}", "text": text}
        else:
            return {"success": False, "message": f"Unknown action: {action}"}

    async def _learn_from_command(self, command: Command, intention: Intention, result: dict):
        try:
            if intention.action == "open" and intention.target and result.get("success"):
                await self.memory.store_preference("app_preference", intention.target, {
                    "app": intention.target,
                    "action": "open",
                    "success": True,
                })

            if result.get("success"):
                await self.memory.store_command_history(command.text, intention.action, result.get("summary", ""))

            if intention.params.get("workflow"):
                await self.memory.increment_workflow_usage(intention.params["workflow"].get("id", ""))
        except Exception as e:
            self.logger.debug(f"Learning failed: {e}")

    def _save_command(self, command: Command):
        db.execute(
            "INSERT INTO commands (id, text, intent, status, risk_level, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (command.id, command.text, command.intent, command.status, command.risk_level, command.created_at),
        )
        db.commit()

    def _update_command(self, command: Command):
        db.execute(
            "UPDATE commands SET intent = ?, status = ?, execution_plan = ?, result = ?, duration_ms = ?, risk_level = ?, completed_at = ? WHERE id = ?",
            (command.intent, command.status, str(command.execution_plan), command.result, command.duration_ms, command.risk_level, command.completed_at, command.id),
        )
        db.commit()

    async def start_voice_loop(self):
        if not self.stt:
            self.logger.error("STT not available for voice loop")
            return
        self._running = True
        self.logger.info("Starting voice command loop")
        while self._running:
            try:
                audio = await self.stt.listen()
                if audio:
                    result = await self.process_voice_command(audio)
                    if result.get("status") == "awaiting_confirmation":
                        self.logger.warning(f"Confirmation required: {result.get('confirmation_message')}")
                    if self.tts and result.get("result"):
                        await self.tts.speak(result["result"])
            except Exception as e:
                self.logger.error(f"Voice loop error: {e}")
                await asyncio.sleep(1)

    def stop_voice_loop(self):
        self._running = False
        self.logger.info("Voice loop stopped")
