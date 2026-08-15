import time
import threading
import logging
from typing import Callable, Optional
from app.config import config
from voice.speech_to_text import stt_engine
from voice.audio import audio_manager

logger = logging.getLogger("MAGNUS.WakeWord")

class WakeWordDetector:
    """Manages wake-word detection ('Magnus') and push-to-talk activation."""
    
    def __init__(self, wake_word: Optional[str] = None):
        self.wake_word = (wake_word or config.wake_word).lower().strip()
        self.is_running = False
        self.callback: Optional[Callable[[str], None]] = None
        self._thread: Optional[threading.Thread] = None

    def start_listening(self, callback: Callable[[str], None]):
        """Start background wake-word listening loop."""
        if not config.wake_word_enabled:
            logger.info("Wake word detection is disabled in configuration.")
            return

        self.callback = callback
        self.is_running = True
        self._thread = threading.Thread(target=self._listener_loop, daemon=True)
        self._thread.start()
        logger.info(f"Wake word detector started for keyword: '{self.wake_word}'")

    def stop_listening(self):
        self.is_running = False

    def _listener_loop(self):
        while self.is_running:
            if audio_manager.is_playing:
                time.sleep(0.3)
                continue

            try:
                # Capture speech utterance
                spoken_text = stt_engine.listen_once()
                if spoken_text:
                    clean = spoken_text.lower().strip()
                    if self.wake_word in clean:
                        # Extract command after wake word if uttered together
                        # e.g. "Magnus, open Chrome" -> "open Chrome"
                        parts = clean.split(self.wake_word, 1)
                        command = parts[1].strip(" ,.!?") if len(parts) > 1 else ""
                        logger.info(f"Wake word '{self.wake_word}' triggered! Command: '{command}'")
                        if self.callback:
                            self.callback(command)
            except Exception as e:
                logger.debug(f"Wake word loop step: {e}")
            time.sleep(0.2)

wakeword_detector = WakeWordDetector()
