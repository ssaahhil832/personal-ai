import io
import wave
import struct
from typing import Optional, Callable

import numpy as np

from app.utils.logger import aura_logger


class STTService:
    def __init__(self, model_name: str = "base", device: str = "cpu", on_interim: Optional[Callable] = None):
        self.model_name = model_name
        self.device = device
        self.on_interim = on_interim
        self._model = None
        self.logger = aura_logger
        self.logger.info(f"STT service initialized (model={model_name}, device={device})")

    async def _load_model(self):
        if self._model is not None:
            return
        try:
            from faster_whisper import WhisperModel
            self._model = WhisperModel(self.model_name, device=self.device, compute_type="int8" if self.device == "cpu" else "float16")
            self.logger.info("Whisper model loaded successfully")
        except ImportError:
            self.logger.warning("faster-whisper not installed, falling back to whisper")
            import whisper
            self._model = whisper.load_model(self.model_name)
        except Exception as e:
            self.logger.error(f"Failed to load STT model: {e}")
            raise

    async def transcribe(self, audio_data: bytes) -> Optional[str]:
        await self._load_model()
        try:
            audio_array = self._bytes_to_numpy(audio_data)
            segments, info = self._model.transcribe(audio_array, beam_size=5, language="en")
            text = " ".join(segment.text for segment in segments)
            self.logger.info(f"Transcribed: {text[:100]}")
            return text.strip()
        except Exception as e:
            self.logger.error(f"Transcription failed: {e}")
            return None

    async def transcribe_file(self, file_path: str) -> Optional[str]:
        await self._load_model()
        try:
            segments, info = self._model.transcribe(file_path, beam_size=5, language="en")
            text = " ".join(segment.text for segment in segments)
            return text.strip() or None
        except Exception as e:
            self.logger.error(f"File transcription failed: {e}")
            return None

    async def listen(self) -> Optional[bytes]:
        try:
            import pyaudio
            CHUNK = 1024
            FORMAT = pyaudio.paInt16
            CHANNELS = 1
            RATE = 16000
            RECORD_SECONDS = 5

            p = pyaudio.PyAudio()
            stream = p.open(format=FORMAT, channels=CHANNELS, rate=RATE, input=True, frames_per_buffer=CHUNK)

            self.logger.debug("Listening...")
            frames = []
            for _ in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
                data = stream.read(CHUNK, exception_on_overflow=False)
                frames.append(data)

            stream.stop_stream()
            stream.close()
            p.terminate()

            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(p.get_sample_size(FORMAT))
                wf.setframerate(RATE)
                wf.writeframes(b"".join(frames))

            self.logger.debug(f"Recorded {len(frames) * CHUNK / RATE:.1f}s of audio")
            return buffer.getvalue()
        except ImportError:
            self.logger.error("pyaudio not installed. Cannot listen.")
            return None
        except Exception as e:
            self.logger.error(f"Audio capture failed: {e}")
            return None

    def _bytes_to_numpy(self, audio_bytes: bytes) -> np.ndarray:
        with io.BytesIO(audio_bytes) as buf:
            with wave.open(buf, "rb") as wf:
                frames = wf.readframes(wf.getnframes())
                dtype = np.int16 if wf.getsampwidth() == 2 else np.int32
                audio_array = np.frombuffer(frames, dtype=dtype).astype(np.float32) / 32768.0
        return audio_array
