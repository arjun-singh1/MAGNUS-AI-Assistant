import threading
import logging
from typing import Optional

logger = logging.getLogger("MAGNUS.Audio")

class AudioManager:
    """Manages audio devices, playback state, and emergency interruption."""
    def __init__(self):
        self.is_playing = False
        self.is_recording = False
        self._stop_event = threading.Event()

    def request_stop(self):
        """Signal immediate stop to any active audio playback or recording."""
        self._stop_event.set()
        self.is_playing = False
        self.is_recording = False

    def reset_stop(self):
        self._stop_event.clear()

    @property
    def should_stop(self) -> bool:
        return self._stop_event.is_set()

audio_manager = AudioManager()
