import numpy as np
from typing import Optional

from app.utils.logger import aura_logger


class VoiceActivityDetector:
    def __init__(
        self,
        sample_rate: int = 16000,
        frame_ms: int = 30,
        threshold: float = 0.02,
        min_speech_frames: int = 5,
        silence_frames: int = 15,
    ):
        self.sample_rate = sample_rate
        self.frame_size = int(sample_rate * frame_ms / 1000)
        self.threshold = threshold
        self.min_speech_frames = min_speech_frames
        self.silence_frames = silence_frames
        self.logger = aura_logger

    def is_speech(self, audio_frame: np.ndarray) -> bool:
        energy = np.sqrt(np.mean(audio_frame**2))
        return energy > self.threshold

    def detect_activity(self, audio_data: np.ndarray) -> Optional[tuple[int, int]]:
        num_frames = len(audio_data) // self.frame_size
        speech_flags = []

        for i in range(num_frames):
            frame = audio_data[i * self.frame_size : (i + 1) * self.frame_size]
            speech_flags.append(self.is_speech(frame))

        speech_start = None
        speech_end = None
        consecutive_speech = 0
        consecutive_silence = 0
        in_speech = False

        for i, is_speech in enumerate(speech_flags):
            if is_speech:
                consecutive_speech += 1
                consecutive_silence = 0
                if consecutive_speech >= self.min_speech_frames and not in_speech:
                    speech_start = (i - self.min_speech_frames + 1) * self.frame_size
                    in_speech = True
            else:
                if in_speech:
                    consecutive_silence += 1
                    if consecutive_silence >= self.silence_frames:
                        speech_end = (i - self.silence_frames) * self.frame_size
                        break
                else:
                    consecutive_speech = 0
                    consecutive_silence = 0

        if in_speech and speech_end is None:
            speech_end = len(audio_data)

        if speech_start is not None and speech_end is not None:
            return (speech_start, speech_end)
        return None

    def compute_audio_energy(self, audio_data: np.ndarray) -> float:
        return float(np.sqrt(np.mean(audio_data**2)))
