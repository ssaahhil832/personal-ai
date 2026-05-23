from typing import Optional

from app.models.entities import Intention, ExecutionPlan, Command
from app.utils.helpers import generate_id, timestamp
from app.utils.logger import aura_logger


class ExecutionPlanner:
    def __init__(self):
        self.logger = aura_logger

    async def create_plan(self, command: Command, intention: Intention) -> ExecutionPlan:
        self.logger.info(f"Creating execution plan for command: {command.id}")

        steps = self._generate_steps(intention)
        total_steps = len(steps)

        plan = ExecutionPlan(
            command_id=command.id,
            steps=steps,
            total_steps=total_steps,
            risk_level=self._determine_risk_level(intention.risk_score),
        )

        self.logger.info(f"Plan created: {total_steps} steps, risk={plan.risk_level}")
        return plan

    def _generate_steps(self, intention: Intention) -> list[dict]:
        action = intention.action
        target = intention.target
        params = intention.params

        step_templates = {
            "open": self._steps_open,
            "close": self._steps_close,
            "search": self._steps_search,
            "create": self._steps_create,
            "delete": self._steps_delete,
            "execute": self._steps_execute,
            "play": self._steps_play,
            "type": self._steps_type,
            "click": self._steps_click,
            "scroll": self._steps_scroll,
            "screenshot": self._steps_screenshot,
            "email": self._steps_email,
            "send_email": self._steps_send_email,
            "message": self._steps_message,
            "send_message": self._steps_send_message,
            "whatsapp": self._steps_whatsapp,
            "notify": self._steps_notify,
            "volume": self._steps_volume,
            "shutdown": self._steps_shutdown,
            "lock": self._steps_lock,
            "summarize": self._steps_summarize,
            "compound": self._steps_compound,
        }

        generator = step_templates.get(action, self._steps_unknown)
        return generator(target, params)

    def _steps_open(self, target: Optional[str], params: dict) -> list[dict]:
        steps = []
        if "workflow" in params:
            for step in params["workflow"].get("steps", []):
                steps.append(self._make_step(step.get("action", "open"), step.get("target", target)))
            return steps

        # Multi-open handling: "open Chrome and VS Code"
        if target and " and " in target:
            apps = [a.strip() for a in target.split(" and ")]
            for app in apps:
                steps.append(self._make_step("open", app))
            return steps

        steps.append(self._make_step("open", target, params))
        return steps

    def _steps_close(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("close", target, params)]

    def _steps_search(self, target: Optional[str], params: dict) -> list[dict]:
        query = params.get("query", "")
        engine = target or "google"
        return [
            self._make_step("open_browser"),
            self._make_step("navigate", f"https://www.{engine}.com/search?q={query}"),
            self._make_step("search", query, {"engine": engine}),
        ]

    def _steps_create(self, target: Optional[str], params: dict) -> list[dict]:
        item_type = params.get("type", "folder")
        name = params.get("name", target or "untitled")
        return [self._make_step("create", name, {"type": item_type})]

    def _steps_delete(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("confirm_delete", target),
            self._make_step("delete", target, params),
        ]

    def _steps_execute(self, target: Optional[str], params: dict) -> list[dict]:
        command = params.get("command", target)
        return [
            self._make_step("open_terminal"),
            self._make_step("execute_command", command or "echo hello", {"shell": True}),
        ]

    def _steps_play(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("open", "spotify"),
            self._make_step("play", target, {"type": "music"}),
        ]

    def _steps_type(self, target: Optional[str], params: dict) -> list[dict]:
        text = params.get("text", target or "")
        return [self._make_step("type_text", text)]

    def _steps_click(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("click", target, params)]

    def _steps_scroll(self, target: Optional[str], params: dict) -> list[dict]:
        direction = params.get("direction", "down")
        amount = params.get("amount", 3)
        return [self._make_step("scroll", None, {"direction": direction, "amount": amount})]

    def _steps_screenshot(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("screenshot", None, {"region": params.get("region", "full")})]

    def _steps_email(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("open", "outlook"),
            self._make_step("compose_email", params.get("to", ""), {"subject": params.get("subject", ""), "body": params.get("body", "")}),
        ]

    def _steps_message(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("open_message_app"),
            self._make_step("send_message", params.get("to", ""), {"text": params.get("text", "")}),
        ]

    def _steps_send_message(self, target: Optional[str], params: dict) -> list[dict]:
        recipient = params.get("recipient", target or "")
        message = params.get("message", "")
        return [
            self._make_step("open", "chrome"),
            self._make_step("navigate", "https://web.whatsapp.com"),
            self._make_step("wait", None, {"seconds": 5}),
            self._make_step("send_whatsapp", recipient, {"message": message}),
            self._make_step("notify", f"Message sent to {recipient}", {"title": "AURA"}),
        ]

    def _steps_send_email(self, target: Optional[str], params: dict) -> list[dict]:
        recipient = params.get("recipient", target or "")
        subject = params.get("subject", "Message from AURA")
        message = params.get("message", "")
        return [
            self._make_step("open", "outlook"),
            self._make_step("compose_email", recipient, {"subject": subject, "body": message}),
        ]

    def _steps_whatsapp(self, target: Optional[str], params: dict) -> list[dict]:
        return self._steps_send_message(target, params)

    def _steps_summarize(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("read_clipboard"),
            self._make_step("summarize_text", target or params.get("text", ""), {}),
        ]

    def _steps_compound(self, target: Optional[str], params: dict) -> list[dict]:
        sub_actions = params.get("sub_actions", [])
        recipient = params.get("recipient", "")
        message = params.get("message", "")
        steps = []
        if "open" in sub_actions:
            steps.append(self._make_step("open", target))
        if "search" in sub_actions:
            steps.append(self._make_step("search", params.get("search_query", target or ""), {"query": params.get("search_query", "")}))
        if "send_message" in sub_actions:
            steps.append(self._make_step("open", "chrome"))
            steps.append(self._make_step("navigate", "https://web.whatsapp.com"))
            steps.append(self._make_step("wait", None, {"seconds": 5}))
            steps.append(self._make_step("send_whatsapp", recipient, {"message": message}))
        return steps

    def _steps_notify(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("show_notification", params.get("message", target or ""), {"title": params.get("title", "AURA")})]

    def _steps_volume(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("set_volume", None, params)]

    def _steps_shutdown(self, target: Optional[str], params: dict) -> list[dict]:
        return [
            self._make_step("confirm_destructive", "Shutting down system"),
            self._make_step("shutdown_system"),
        ]

    def _steps_lock(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("lock_system")]

    def _steps_unknown(self, target: Optional[str], params: dict) -> list[dict]:
        return [self._make_step("unknown_command", target, params)]

    def _make_step(self, action: str, target: Optional[str] = None, params: Optional[dict] = None) -> dict:
        return {
            "id": generate_id(),
            "action": action,
            "target": target,
            "params": params or {},
            "status": "pending",
        }

    def _determine_risk_level(self, risk_score: float) -> str:
        if risk_score >= 0.7:
            return "high"
        if risk_score >= 0.4:
            return "medium"
        return "low"
