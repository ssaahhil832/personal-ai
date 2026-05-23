import subprocess
from pathlib import Path
from typing import Optional

from app.models.database import db
from app.utils.helpers import generate_id, timestamp
from app.utils.logger import aura_logger


class AppLauncher:
    KNOWN_APPS: dict[str, str] = {
        "chrome": "start chrome",
        "google chrome": "start chrome",
        "vscode": "code",
        "vs code": "code",
        "visual studio code": "code",
        "terminal": "start cmd",
        "cmd": "start cmd",
        "command prompt": "start cmd",
        "powershell": "start powershell",
        "notepad": "notepad",
        "notepad++": "start notepad++",
        "spotify": "start spotify:",
        "calculator": "calc",
        "explorer": "explorer",
        "file explorer": "explorer",
        "this pc": "explorer",
        "settings": "start ms-settings:",
        "task manager": "taskmgr",
        "outlook": "start outlook",
        "word": "start winword",
        "microsoft word": "start winword",
        "excel": "start excel",
        "microsoft excel": "start excel",
        "powerpoint": "start powerpnt",
        "slack": "start slack",
        "discord": "start discord",
        "edge": "start msedge",
        "microsoft edge": "start msedge",
        "firefox": "start firefox",
        "opera": "start opera",
        "whatsapp": "start whatsapp",
        "telegram": "start telegram",
        "zoom": "start zoom",
        "teams": "start teams",
        "microsoft teams": "start teams",
        "control panel": "control",
        "device manager": "devmgmt.msc",
        "task scheduler": "taskschd.msc",
        "services": "services.msc",
        "registry editor": "regedit",
        "system info": "msinfo32",
    }

    def __init__(self):
        self.logger = aura_logger

    def launch(self, app_name: str) -> dict:
        normalized = app_name.lower().strip()
        command = self.KNOWN_APPS.get(normalized)

        if not command:
            command = self._search_registered(normalized)

        if not command:
            command = self._search_path(normalized)

        if not command:
            command = f"start {app_name}"

        try:
            self.logger.info(f"Launching: {app_name} via {command}")
            subprocess.Popen(command, shell=True)
            self._record_launch(app_name)
            return {"success": True, "message": f"Launched {app_name}"}
        except Exception as e:
            self.logger.error(f"Launch failed for {app_name}: {e}")
            return {"success": False, "message": f"Failed to launch {app_name}: {e}"}

    def _search_registered(self, name: str) -> Optional[str]:
        try:
            result = db.fetch_one(
                "SELECT path FROM app_registry WHERE LOWER(name) = ? OR aliases LIKE ?",
                (name, f"%{name}%"),
            )
            if result and result["path"]:
                return f'start "" "{result["path"]}"'
        except Exception:
            pass
        return None

    def _search_path(self, name: str) -> Optional[str]:
        common_dirs = [
            Path(os.environ.get("ProgramFiles", "C:\\Program Files")),
            Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")),
            Path(os.environ.get("LOCALAPPDATA", "C:\\Users\\Default\\AppData\\Local")),
        ]
        for directory in common_dirs:
            for exe in directory.rglob(f"{name}.exe"):
                if exe.is_file():
                    return f'start "" "{exe}"'
            for exe in directory.rglob(f"{name}*.exe"):
                if exe.is_file():
                    return f'start "" "{exe}"'
        return None

    def _record_launch(self, app_name: str):
        try:
            existing = db.fetch_one("SELECT id FROM app_registry WHERE LOWER(name) = ?", (app_name.lower(),))
            if existing:
                db.execute(
                    "UPDATE app_registry SET launch_count = launch_count + 1, last_launched_at = ? WHERE id = ?",
                    (timestamp(), existing["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO app_registry (id, name, launch_count, last_launched_at) VALUES (?, ?, 1, ?)",
                    (generate_id(), app_name, timestamp()),
                )
            db.commit()
        except Exception as e:
            self.logger.debug(f"Failed to record launch: {e}")


import os
