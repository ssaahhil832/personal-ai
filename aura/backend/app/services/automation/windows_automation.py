import asyncio
import subprocess
import time
from pathlib import Path
from typing import Optional, Any

import pyautogui
import pygetwindow as gw

from app.config import config
from app.utils.logger import aura_logger


pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.1


class WindowsAutomation:
    def __init__(self):
        self.logger = aura_logger
        self._terminal_processes: list[subprocess.Popen] = []

    async def launch_app(self, app_name: str) -> dict:
        self.logger.info(f"Launching app: {app_name}")
        try:
            app_map = {
                "chrome": "start chrome",
                "vscode": "code",
                "vs code": "code",
                "visual studio code": "code",
                "terminal": "start cmd",
                "cmd": "start cmd",
                "powershell": "start powershell",
                "notepad": "notepad",
                "spotify": "start spotify:",
                "calculator": "calc",
                "explorer": "explorer",
                "file explorer": "explorer",
                "settings": "start ms-settings:",
                "task manager": "taskmgr",
                "outlook": "start outlook",
                "word": "start winword",
                "excel": "start excel",
                "slack": "start slack",
                "discord": "start discord",
                "edge": "start msedge",
            }

            command = app_map.get(app_name.lower(), app_name)

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: subprocess.Popen(command, shell=True)
            )

            await asyncio.sleep(1.5)
            self._log_automation("open", app_name, "completed")
            return {"success": True, "message": f"Opened {app_name}"}
        except Exception as e:
            self.logger.error(f"Failed to launch {app_name}: {e}")
            self._log_automation("open", app_name, "failed", str(e))
            return {"success": False, "message": f"Failed to open {app_name}: {e}"}

    async def close_app(self, app_name: str) -> dict:
        self.logger.info(f"Closing app: {app_name}")
        try:
            windows = gw.getWindowsWithTitle(app_name)
            if not windows:
                return {"success": False, "message": f"No window found for {app_name}"}

            loop = asyncio.get_event_loop()
            for win in windows:
                await loop.run_in_executor(None, win.close)

            self._log_automation("close", app_name, "completed")
            return {"success": True, "message": f"Closed {app_name}"}
        except Exception as e:
            self.logger.error(f"Failed to close {app_name}: {e}")
            return {"success": False, "message": f"Failed to close {app_name}: {e}"}

    async def execute_command(self, command: str, params: Optional[dict] = None) -> dict:
        self.logger.info(f"Executing command: {command}")
        try:
            shell = params.get("shell", True) if params else True
            loop = asyncio.get_event_loop()

            process = await loop.run_in_executor(
                None,
                lambda: subprocess.Popen(
                    command,
                    shell=shell,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
            )
            self._terminal_processes.append(process)

            try:
                stdout, stderr = await loop.run_in_executor(None, process.communicate)
            except Exception:
                process.kill()
                stdout, stderr = process.communicate()

            self._log_automation("execute", command[:50], "completed")
            return {
                "success": process.returncode == 0,
                "message": stdout.strip() or stderr.strip() or f"Command executed (exit code: {process.returncode})",
                "stdout": stdout.strip(),
                "stderr": stderr.strip(),
                "exit_code": process.returncode,
            }
        except Exception as e:
            self.logger.error(f"Command execution failed: {e}")
            return {"success": False, "message": str(e)}

    async def create_item(self, name: str, item_type: str = "folder") -> dict:
        self.logger.info(f"Creating {item_type}: {name}")
        try:
            path = Path.home() / "Desktop" / name
            if item_type == "folder":
                path.mkdir(parents=True, exist_ok=True)
                message = f"Created folder: {name}"
            else:
                path.write_text("")
                message = f"Created file: {name}"

            self._log_automation("create", str(path), "completed")
            return {"success": True, "message": message, "path": str(path)}
        except Exception as e:
            self.logger.error(f"Failed to create {item_type}: {e}")
            return {"success": False, "message": str(e)}

    async def delete_item(self, path: str) -> dict:
        self.logger.warning(f"Deleting: {path}")
        try:
            p = Path(path)
            if p.is_dir():
                import shutil
                shutil.rmtree(p)
            else:
                p.unlink()
            self._log_automation("delete", path, "completed")
            return {"success": True, "message": f"Deleted: {path}"}
        except Exception as e:
            return {"success": False, "message": f"Delete failed: {e}"}

    async def type_text(self, text: str) -> dict:
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: pyautogui.write(text, interval=0.02))
            self._log_automation("type", text[:50], "completed")
            return {"success": True, "message": f"Typed text ({len(text)} chars)"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def click_at(self, x: int, y: int, button: str = "left") -> dict:
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: pyautogui.click(x, y, button=button))
            self._log_automation("click", f"({x}, {y})", "completed")
            return {"success": True, "message": f"Clicked at ({x}, {y})"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def scroll(self, direction: str = "down", amount: int = 3) -> dict:
        try:
            clicks = amount if direction == "down" else -amount
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: pyautogui.scroll(clicks))
            return {"success": True, "message": f"Scrolled {direction} {amount} clicks"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def take_screenshot(self, region: str = "full") -> dict:
        try:
            loop = asyncio.get_event_loop()
            screenshot = await loop.run_in_executor(None, pyautogui.screenshot)
            screenshot_path = config.data_dir / "screenshots"
            screenshot_path.mkdir(exist_ok=True)
            filename = screenshot_path / f"screenshot_{int(time.time())}.png"
            screenshot.save(str(filename))
            return {"success": True, "message": f"Screenshot saved", "path": str(filename)}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def media_play(self, target: Optional[str] = None) -> dict:
        try:
            pyautogui.press("playpause")
            return {"success": True, "message": "Toggled play/pause"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def set_volume(self, params: dict) -> dict:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        try:
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))

            if "level" in params:
                level = min(100, max(0, params["level"])) / 100.0
                volume.SetMasterVolumeLevelScalar(level, None)
                return {"success": True, "message": f"Volume set to {params['level']}%"}
            elif "direction" in params:
                current = volume.GetMasterVolumeLevelScalar()
                delta = 0.1 if params["direction"] == "up" else -0.1
                new_level = max(0.0, min(1.0, current + delta))
                volume.SetMasterVolumeLevelScalar(new_level, None)
                return {"success": True, "message": f"Volume turned {params['direction']}"}
            return {"success": False, "message": "No volume parameters provided"}
        except ImportError:
            self.logger.warning("pycaw not installed, using keyboard volume control")
            if params.get("direction") == "up":
                pyautogui.press("volumeup")
            elif params.get("direction") == "down":
                pyautogui.press("volumedown")
            elif params.get("direction") == "mute":
                pyautogui.press("volumemute")
            return {"success": True, "message": "Volume adjusted via keyboard"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def show_notification(self, message: str, title: str = "AURA") -> dict:
        try:
            from plyer import notification
            notification.notify(title=title, message=message, timeout=5)
            return {"success": True, "message": "Notification shown"}
        except ImportError:
            self.logger.warning("plyer not installed, using PowerShell notification")
            ps_script = f'''
            [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
            $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
            $textNodes = $template.GetElementsByTagName("text")
            $textNodes.Item(0).AppendChild($template.CreateTextNode("{title}")) > $null
            $textNodes.Item(1).AppendChild($template.CreateTextNode("{message}")) > $null
            $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
            [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("AURA").Show($toast)
            '''
            subprocess.run(["powershell", "-Command", ps_script], capture_output=True)
            return {"success": True, "message": "Notification shown"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def lock_workstation(self) -> dict:
        try:
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
            return {"success": True, "message": "Workstation locked"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def shutdown(self) -> dict:
        try:
            subprocess.run(["shutdown", "/s", "/t", "5", "/c", "AURA initiated shutdown"])
            return {"success": True, "message": "Shutting down in 5 seconds"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def get_active_window(self) -> dict:
        try:
            window = gw.getActiveWindow()
            if window:
                return {"success": True, "title": window.title, "bounds": list(window._rect)}
            return {"success": False, "message": "No active window"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def list_windows(self) -> dict:
        try:
            windows = gw.getAllWindows()
            titles = [w.title for w in windows if w.title.strip()]
            return {"success": True, "windows": titles[:20]}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def focus_window(self, title: str) -> dict:
        try:
            windows = gw.getWindowsWithTitle(title)
            if windows:
                windows[0].activate()
                return {"success": True, "message": f"Focused {title}"}
            return {"success": False, "message": f"No window: {title}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def get_screen_resolution(self) -> dict:
        try:
            w, h = pyautogui.size()
            return {"success": True, "width": w, "height": h}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def get_mouse_position(self) -> dict:
        try:
            x, y = pyautogui.position()
            return {"success": True, "x": x, "y": y}
        except Exception as e:
            return {"success": False, "message": str(e)}

    async def send_whatsapp(self, recipient: str, message: str) -> dict:
        self.logger.info(f"Sending WhatsApp to {recipient}: {message}")
        try:
            await asyncio.sleep(3)
            pyautogui.click(400, 200)
            await asyncio.sleep(1)
            pyautogui.write(recipient, interval=0.05)
            await asyncio.sleep(2)
            pyautogui.press("enter")
            await asyncio.sleep(1)
            pyautogui.write(message, interval=0.03)
            await asyncio.sleep(0.5)
            pyautogui.press("enter")
            self._log_automation("send_whatsapp", recipient, "completed")
            return {"success": True, "message": f"Sent WhatsApp to {recipient}"}
        except Exception as e:
            return {"success": False, "message": f"WhatsApp send failed: {e}"}

    async def compose_email(self, recipient: str, subject: str, body: str) -> dict:
        self.logger.info(f"Composing email to {recipient}")
        try:
            await asyncio.sleep(2)
            pyautogui.hotkey("ctrl", "n")
            await asyncio.sleep(1)
            pyautogui.write(recipient, interval=0.03)
            pyautogui.press("tab")
            pyautogui.write(subject, interval=0.03)
            pyautogui.press("tab")
            pyautogui.write(body, interval=0.02)
            self._log_automation("compose_email", recipient, "completed")
            return {"success": True, "message": f"Email composed for {recipient}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def _log_automation(self, action: str, target: str, status: str, error: Optional[str] = None):
        try:
            from app.models.database import db
            from app.utils.helpers import generate_id
            db.execute(
                "INSERT INTO automation_logs (id, action, target, status, error, created_at) VALUES (?, ?, ?, ?, ?, datetime('now'))",
                (generate_id(), action, target, status, error),
            )
            db.commit()
        except Exception as e:
            self.logger.debug(f"Failed to log automation: {e}")
