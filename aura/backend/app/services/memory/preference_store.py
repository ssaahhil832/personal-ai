from typing import Optional, Any

from app.services.memory.memory_manager import MemoryManager
from app.utils.logger import aura_logger


class PreferenceStore:
    def __init__(self, memory_manager: MemoryManager):
        self.memory = memory_manager
        self.logger = aura_logger

    async def get_app_preference(self, app_name: str) -> Optional[str]:
        pref = await self.memory.get_preference(f"app:{app_name}")
        if pref:
            return pref.get("value", {}).get("method", "default")
        return None

    async def set_app_preference(self, app_name: str, method: str):
        await self.memory.store_preference(
            f"app:{app_name}",
            app_name,
            {"method": method, "category": "app_preference"},
        )

    async def get_user_name(self) -> Optional[str]:
        pref = await self.memory.get_preference("user:name")
        return pref.get("value", {}).get("value") if pref else None

    async def set_user_name(self, name: str):
        await self.memory.store_preference("user:name", name, {"category": "user_profile"})

    async def get_voice_settings(self) -> dict:
        pref = await self.memory.get_preference("settings:voice")
        if pref:
            val = pref.get("value", {})
            if isinstance(val, dict):
                return {"rate": val.get("rate", 180), "volume": val.get("volume", 0.9)}
        return {"rate": 180, "volume": 0.9}

    async def set_voice_settings(self, rate: int, volume: float):
        await self.memory.store_preference(
            "settings:voice",
            "voice_settings",
            {"rate": rate, "volume": volume, "category": "settings"},
        )

    async def get_all_preferences(self) -> list[dict]:
        return await self.memory.search("", top_k=100)
