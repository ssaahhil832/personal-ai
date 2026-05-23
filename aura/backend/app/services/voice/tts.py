import asyncio
from typing import Optional

from app.utils.logger import aura_logger
from app.config import config


class TTSService:
    def __init__(self, engine: str = "pyttsx3"):
        self.engine_name = engine
        self._engine = None
        self.logger = aura_logger
        self.logger.info(f"TTS service initialized (engine={engine})")

    def _get_engine(self):
        if self._engine is not None:
            return self._engine
        if self.engine_name == "pyttsx3":
            import pyttsx3
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", 180)
            self._engine.setProperty("volume", 0.9)
            voices = self._engine.getProperty("voices")
            for voice in voices:
                if "female" in voice.name.lower() or "zira" in voice.name.lower():
                    self._engine.setProperty("voice", voice.id)
                    break
        return self._engine

    async def speak(self, text: str) -> bool:
        if not text:
            return False
        try:
            self.logger.info(f"Speaking: {text[:100]}")
            engine = self._get_engine()
            if engine:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, engine.say, text)
                await loop.run_in_executor(None, engine.runAndWait)
                return True
            else:
                self.logger.warning("TTS engine not available")
                return False
        except Exception as e:
            self.logger.error(f"TTS failed: {e}")
            return False

    async def speak_async(self, text: str) -> bool:
        return await self.speak(text)

    def stop(self):
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass

    def set_rate(self, rate: int):
        engine = self._get_engine()
        if engine:
            engine.setProperty("rate", rate)

    def set_volume(self, volume: float):
        engine = self._get_engine()
        if engine:
            engine.setProperty("volume", max(0.0, min(1.0, volume)))
