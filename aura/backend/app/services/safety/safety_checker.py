import re
from typing import Optional

from app.utils.logger import aura_logger


class SafetyChecker:
    DESTRUCTIVE_PATTERNS = [
        r"\bdelete\b.*\bfile\b",
        r"\bdelete\b.*\bfolder\b",
        r"\bremove\b.*\bfile\b",
        r"\bformat\b",
        r"\bshut\s?down\b",
        r"\brestart\b",
        r"\block\b",
        r"\blog\s?out\b",
        r"\breset\b.*\bpassword\b",
        r"\bclean\b.*\bdrive\b",
        r"\bwipe\b",
        r"\bdiskpart\b",
    ]

    DANGEROUS_COMMANDS = [
        r"rm\s+.*[-][rf]",
        r"del\s+.*[/][fq]",
        r"format\s+\w:",
        r"shutdown\s+.*[/][ps]",
        r"reg\s+delete",
        r"diskpart",
        r"taskkill\s+.*[/][f]",
        r"net\s+user.*[/][d]",
    ]

    SENSITIVE_ACTIONS = [
        "send_email", "send_message", "post_social", "make_payment",
        "delete_account", "change_password", "access_camera", "access_mic",
    ]

    def __init__(self):
        self.logger = aura_logger

    def check_command(self, text: str) -> dict:
        risk_score = 0.0
        risk_factors = []
        requires_confirmation = False

        for pattern in self.DESTRUCTIVE_PATTERNS:
            if re.search(pattern, text.lower()):
                risk_score += 0.3
                risk_factors.append(f"Destructive action detected: {pattern}")
                requires_confirmation = True

        for pattern in self.DANGEROUS_COMMANDS:
            if re.search(pattern, text.lower()):
                risk_score += 0.4
                risk_factors.append(f"Dangerous command detected: {pattern}")
                requires_confirmation = True

        risk_score = min(1.0, risk_score)

        return {
            "safe": risk_score < 0.7,
            "risk_score": round(risk_score, 2),
            "risk_level": self._get_risk_level(risk_score),
            "risk_factors": risk_factors,
            "requires_confirmation": requires_confirmation,
            "message": self._generate_message(risk_score, risk_factors),
        }

    def check_action(self, action: str, target: Optional[str] = None) -> dict:
        risk_score = 0.0
        risk_factors = []

        if action in ("delete", "remove"):
            risk_score = 0.7
            risk_factors.append(f"Deleting: {target}")
        elif action in ("shutdown", "restart"):
            risk_score = 0.6
            risk_factors.append("System state change")
        elif action in ("lock", "logoff"):
            risk_score = 0.4
            risk_factors.append("Session change")
        elif action in ("execute",):
            risk_score = 0.3
            risk_factors.append(f"Executing: {target}")
        elif action in ("email", "message"):
            risk_score = 0.3
            risk_factors.append("Sending communication")

        return {
            "safe": risk_score < 0.7,
            "risk_score": round(risk_score, 2),
            "risk_level": self._get_risk_level(risk_score),
            "risk_factors": risk_factors,
            "requires_confirmation": risk_score >= 0.4,
            "message": self._generate_message(risk_score, risk_factors),
        }

    def check_command_line(self, command: str) -> dict:
        risk_score = 0.0
        risk_factors = []

        for pattern in self.DANGEROUS_COMMANDS:
            if re.search(pattern, command.lower()):
                risk_score += 0.35
                risk_factors.append(f"Blacklisted command pattern: {pattern}")

        if "sudo" in command.lower() or "runas" in command.lower():
            risk_score += 0.15
            risk_factors.append("Elevated privileges requested")

        risk_score = min(1.0, risk_score)

        return {
            "safe": risk_score < 0.6,
            "risk_score": round(risk_score, 2),
            "risk_level": self._get_risk_level(risk_score),
            "risk_factors": risk_factors,
            "requires_confirmation": risk_score >= 0.3,
            "message": self._generate_message(risk_score, risk_factors),
        }

    def _get_risk_level(self, score: float) -> str:
        if score >= 0.7:
            return "high"
        if score >= 0.4:
            return "medium"
        return "low"

    def _generate_message(self, score: float, factors: list[str]) -> str:
        if score >= 0.7:
            return "⚠️ This action is potentially dangerous. Are you sure?"
        if score >= 0.4:
            return f"⚠️ Please confirm: {factors[0] if factors else 'this action'}"
        return "Action appears safe."
