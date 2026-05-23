from typing import Optional

from app.utils.logger import aura_logger


class RiskAnalyzer:
    RISK_THRESHOLDS = {
        "safe": 0.3,
        "moderate": 0.6,
        "dangerous": 1.0,
    }

    def __init__(self):
        self.logger = aura_logger

    def analyze(self, action: str, target: Optional[str] = None, context: Optional[dict] = None) -> dict:
        score = 0.0
        reasons = []

        action_scores = {
            "delete": 0.8, "format": 0.95, "shutdown": 0.7, "restart": 0.6,
            "lock": 0.4, "execute": 0.5, "email": 0.3, "message": 0.3,
            "type": 0.2, "click": 0.1, "scroll": 0.1, "open": 0.1,
            "search": 0.05, "close": 0.1, "play": 0.1, "volume": 0.1,
            "screenshot": 0.2, "notify": 0.05, "create": 0.2,
        }

        score = action_scores.get(action, 0.3)

        if score > 0.3:
            reasons.append(f"Action '{action}' has base risk {score}")

        if target and any(d in target.lower() for d in ["system32", "windows", "boot", "program files"]):
            score = min(1.0, score + 0.2)
            reasons.append(f"Target '{target}' is a protected system path")

        if context:
            if context.get("sudo") or context.get("admin"):
                score = min(1.0, score + 0.2)
                reasons.append("Elevated privileges requested")
            if context.get("force"):
                score = min(1.0, score + 0.15)
                reasons.append("Force flag detected")

        level = "safe"
        if score >= self.RISK_THRESHOLDS["moderate"]:
            level = "moderate"
        if score >= self.RISK_THRESHOLDS["dangerous"]:
            level = "dangerous"

        requires = level in ("moderate", "dangerous")

        return {
            "risk_score": round(score, 2),
            "risk_level": level,
            "requires_confirmation": requires,
            "reasons": reasons,
            "message": self._build_message(score, reasons),
        }

    def _build_message(self, score: float, reasons: list[str]) -> str:
        if score >= 0.7:
            msg = "HIGH RISK: "
        elif score >= 0.4:
            msg = "MEDIUM RISK: "
        else:
            msg = "Low risk. "

        if reasons:
            msg += ". ".join(reasons)
        else:
            msg += "Action appears safe."

        if score >= 0.4:
            msg += " Do you want to proceed?"
        return msg
