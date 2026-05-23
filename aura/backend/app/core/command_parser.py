import re
from typing import Optional

from app.utils.logger import aura_logger
from app.utils.helpers import normalize_command


class CommandParser:
    ACTION_PATTERNS = {
        r"\bopen\b": "open",
        r"\blaunch\b": "open",
        r"\bstart\b": "open",
        r"\brun\b": "execute",
        r"\bsearch\b": "search",
        r"\bcreate\b": "create",
        r"\bdelete\b": "delete",
        r"\bremove\b": "delete",
        r"\bclose\b": "close",
        r"\bstop\b": "close",
        r"\bshut\s?down\b": "shutdown",
        r"\brestart\b": "restart",
        r"\bsleep\b": "sleep",
        r"\block\b": "lock",
        r"\bplay\b": "play",
        r"\bpause\b": "pause",
        r"\bnext\b": "next",
        r"\bvolume\b": "volume",
        r"\btype\b": "type",
        r"\bclick\b": "click",
        r"\bscroll\b": "scroll",
        r"\bscreenshot\b": "screenshot",
        r"\bfile\b": "file",
        r"\bfolder\b": "folder",
        r"\bemail\b": "email",
        r"\bmessage\b": "message",
        r"\bnotify\b": "notify",
        r"\bremind\b": "remind",
        r"\bsend\b.*\bmessage\b": "send_message",
        r"\bsend\b.*\bwhatsapp\b": "send_message",
        r"\bsend\b.*\bmail\b": "send_email",
        r"\bsend\b.*\bemail\b": "send_email",
        r"\bwhatsapp\b": "whatsapp",
        r"\bsummarize\b": "summarize",
    }

    TARGET_PATTERNS = [
        (r"(?:(?:open|launch|start|close|stop)\s+)?(\w+(?:\s+\w+)?)(?:\s+and\s+|\s*$)", 1),
        (r"(?:search\s+)(?:for\s+)?(.+)", 1),
        (r"(?:create\s+(?:a|an)\s+)(\w+\s*\w*)", 1),
        (r"(?:play\s+)(.+)", 1),
        (r"(?:send\s+(?:a\s+)?message\s+to\s+)(\w+)", 1),
        (r"(?:send\s+(?:a\s+)?mail\s+to\s+)(\w+)", 1),
        (r"(?:send\s+(?:a\s+)?whatsapp\s+to\s+)(\w+)", 1),
        (r"(?:saying\s+|with\s+message\s+)(.+?)(?:\s+and\s+|$)", 1),
    ]

    COMPOUND_PATTERNS = [
        (r"open\s+(\w+)\s+and\s+send\s+(?:a\s+)?message\s+to\s+(\w+)\s+saying\s+(.+)", ["open", "send_message"]),
        (r"open\s+(\w+)\s+and\s+search\s+(?:for\s+)?(.+)", ["open", "search"]),
        (r"shutdown\s+(?:after|in)\s+(\d+)\s+(?:minutes|min|mins)", ["shutdown"]),
    ]

    APP_ALIASES = {
        "chrome": ["google chrome", "browser"],
        "vscode": ["visual studio code", "code", "vs code"],
        "spotify": ["spotify music"],
        "terminal": ["cmd", "command prompt", "powershell", "console"],
        "notepad": ["notepad++", "editor"],
        "explorer": ["file explorer", "this pc", "my computer"],
        "outlook": ["microsoft outlook", "mail"],
        "word": ["microsoft word", "winword"],
        "excel": ["microsoft excel"],
        "slack": ["slack chat"],
        "discord": ["discord chat"],
        "calculator": ["calc"],
        "settings": ["windows settings"],
        "task manager": ["taskmgr"],
    }

    def __init__(self):
        self.logger = aura_logger

    def parse(self, text: str) -> dict:
        normalized = normalize_command(text)
        self.logger.info(f"Parsing command: {normalized}")

        # Check for compound commands first
        compound = self._check_compound(normalized)
        if compound:
            return compound

        action = self._extract_action(normalized)
        target = self._extract_target(normalized, action)
        params = self._extract_params(normalized, action, target)

        intent = {
            "action": action,
            "target": target,
            "raw_text": text,
            "normalized": normalized,
            "params": params,
            "confidence": self._calculate_confidence(action, target),
        }

        self.logger.debug(f"Parsed intent: {intent}")
        return intent

    def _check_compound(self, text: str) -> Optional[dict]:
        for pattern, actions in self.COMPOUND_PATTERNS:
            match = re.search(pattern, text)
            if match:
                groups = match.groups()
                if "send_message" in actions:
                    return {
                        "action": "compound",
                        "target": groups[0],
                        "params": {
                            "sub_actions": actions,
                            "recipient": groups[1],
                            "message": groups[2],
                        },
                        "raw_text": text,
                        "normalized": text,
                        "confidence": 0.85,
                    }
                if "shutdown" in actions:
                    return {
                        "action": "shutdown",
                        "target": None,
                        "params": {"delay_minutes": int(groups[0])},
                        "raw_text": text,
                        "normalized": text,
                        "confidence": 0.9,
                    }
        return None

    def _extract_action(self, text: str) -> str:
        for pattern, action in self.ACTION_PATTERNS.items():
            if re.search(pattern, text):
                return action
        return "unknown"

    def _extract_target(self, text: str, action: str) -> Optional[str]:
        for pattern, group in self.TARGET_PATTERNS:
            match = re.search(pattern, text)
            if match:
                target = match.group(group).strip()
                resolved = self._resolve_alias(target)
                return resolved or target

        words = text.split()
        if len(words) > 1:
            return words[-1]
        return None

    def _extract_params(self, text: str, action: str, target: Optional[str]) -> dict:
        params = {}
        if action == "search":
            search_terms = re.sub(r"^(search\s+for\s*|search\s+)", "", text)
            params["query"] = search_terms.strip()
        elif action == "create":
            if "folder" in text:
                params["type"] = "folder"
            elif "file" in text:
                params["type"] = "file"
            name_match = re.search(r"(?:called|named)\s+[\"']?([^\"']+)[\"']?", text)
            if name_match:
                params["name"] = name_match.group(1).strip()
            else:
                after_create = re.sub(r"^create\s+(?:a|an|new\s+)?(?:\w+\s+)?", "", text)
                params["name"] = after_create.strip().strip("\"'")
        elif action == "volume":
            vol_match = re.search(r"(\d+)", text)
            if vol_match:
                params["level"] = int(vol_match.group(1))
            direction = re.search(r"\b(up|down|mute|max)\b", text)
            if direction:
                params["direction"] = direction.group(1)
        elif action in ("send_message", "send_email", "whatsapp"):
            # Extract recipient
            recip = re.search(r"(?:to\s+)(\w+)", text)
            if recip:
                params["recipient"] = recip.group(1)
            # Extract message content after "saying" or "with message"
            msg = re.search(r"(?:saying\s+|with\s+message\s+)(.+?)(?:\s+and\s+|$)", text)
            if msg:
                params["message"] = msg.group(1).strip()
        elif action == "shutdown":
            delay = re.search(r"(?:after|in)\s+(\d+)", text)
            if delay:
                params["delay_minutes"] = int(delay.group(1))
        return params

    def _resolve_alias(self, target: str) -> Optional[str]:
        tl = target.lower()
        for canonical, aliases in self.APP_ALIASES.items():
            if tl == canonical or tl in aliases:
                return canonical
        return None

    def _calculate_confidence(self, action: str, target: Optional[str]) -> float:
        if action != "unknown" and target:
            return 0.85
        elif action != "unknown":
            return 0.6
        return 0.3

    def is_destructive(self, action: str) -> bool:
        return action in ("delete", "shutdown", "restart", "sleep", "lock")

    def is_dangerous(self, text: str) -> bool:
        dangerous = ["format", "diskpart", "rmdir /s", "del /f", "shutdown /p"]
        return any(d in text.lower() for d in dangerous)
