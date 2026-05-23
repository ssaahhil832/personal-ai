from typing import Optional

import pyautogui
import pyperclip

from app.utils.logger import aura_logger


pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


class KeyboardMouseController:
    def __init__(self):
        self.logger = aura_logger

    def type_text(self, text: str, interval: float = 0.02):
        pyautogui.write(text, interval=interval)
        return {"success": True, "message": f"Typed {len(text)} characters"}

    def type_with_clipboard(self, text: str):
        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")
        return {"success": True, "message": "Pasted from clipboard"}

    def press_key(self, key: str):
        pyautogui.press(key)
        return {"success": True, "message": f"Pressed {key}"}

    def hotkey(self, *keys: str):
        pyautogui.hotkey(*keys)
        return {"success": True, "message": f"Hotkey: {'+'.join(keys)}"}

    def click(self, x: int, y: int, button: str = "left", clicks: int = 1):
        pyautogui.click(x, y, button=button, clicks=clicks)
        return {"success": True, "message": f"Clicked ({x}, {y})"}

    def double_click(self, x: int, y: int):
        return self.click(x, y, clicks=2)

    def right_click(self, x: int, y: int):
        return self.click(x, y, button="right")

    def move_mouse(self, x: int, y: int, duration: float = 0.3):
        pyautogui.moveTo(x, y, duration=duration)
        return {"success": True, "message": f"Moved to ({x}, {y})"}

    def drag(self, start_x: int, start_y: int, end_x: int, end_y: int, duration: float = 0.5):
        pyautogui.moveTo(start_x, start_y)
        pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
        return {"success": True, "message": f"Dragged from ({start_x},{start_y}) to ({end_x},{end_y})"}

    def scroll(self, clicks: int):
        pyautogui.scroll(clicks)
        direction = "up" if clicks > 0 else "down"
        return {"success": True, "message": f"Scrolled {direction} {abs(clicks)}"}

    def get_position(self) -> tuple[int, int]:
        return pyautogui.position()

    def screenshot(self, region: Optional[tuple[int, int, int, int]] = None) -> str:
        img = pyautogui.screenshot(region=region)
        import time
        from pathlib import Path
        from app.config import config
        path = config.data_dir / "screenshots"
        path.mkdir(exist_ok=True)
        filename = path / f"screenshot_{int(time.time())}.png"
        img.save(str(filename))
        return str(filename)

    def locate_on_screen(self, image_path: str, confidence: float = 0.9) -> Optional[tuple[int, int, int, int]]:
        try:
            location = pyautogui.locateOnScreen(image_path, confidence=confidence)
            return location
        except Exception as e:
            self.logger.error(f"Image search failed: {e}")
            return None

    def locate_all(self, image_path: str, confidence: float = 0.9) -> list:
        try:
            return list(pyautogui.locateAllOnScreen(image_path, confidence=confidence))
        except Exception:
            return []
