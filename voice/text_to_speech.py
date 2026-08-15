import sys
import subprocess
import threading
import logging
from typing import Optional, Callable
from app.config import config
from voice.audio import audio_manager

logger = logging.getLogger("MAGNUS.TTS")

class TextToSpeech:
    """Non-blocking text-to-speech engine with instant interruption support."""
    def __init__(self):
        self.engine_type = config.tts_engine.lower()
        self.rate = config.tts_rate
        self.volume = config.tts_volume
        self.current_process: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()

    def speak(self, text: str, on_complete: Optional[Callable[[], None]] = None):
        """Speak text in a non-blocking background thread."""
        if not text or not text.strip():
            if on_complete:
                on_complete()
            return

        thread = threading.Thread(target=self._speak_worker, args=(text, on_complete), daemon=True)
        thread.start()

    def stop(self):
        """Immediately terminate active speech output."""
        audio_manager.request_stop()
        with self._lock:
            if self.current_process:
                try:
                    self.current_process.kill()
                except Exception:
                    pass
                self.current_process = None

    def _speak_worker(self, text: str, on_complete: Optional[Callable[[], None]]):
        audio_manager.reset_stop()
        audio_manager.is_playing = True

        # Sanitize text for shell/powershell script
        clean_text = text.replace("'", "''").replace('"', '`"')

        try:
            if sys.platform == "win32":
                # Use Windows SAPI via PowerShell System.Speech for zero external dependency & crystal clear voice
                ps_script = f"""
Add-Type -AssemblyName System.Speech;
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer;
$synth.Rate = {int((self.rate - 150) / 15)};
$synth.Volume = {int(self.volume * 100)};
$synth.Speak('{clean_text}');
"""
                with self._lock:
                    if audio_manager.should_stop:
                        return
                    self.current_process = subprocess.Popen(
                        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE
                    )

                self.current_process.wait()
            else:
                logger.info(f"[TTS Output]: {text}")
        except Exception as e:
            logger.error(f"TTS execution error: {e}")
        finally:
            with self._lock:
                self.current_process = None
            audio_manager.is_playing = False
            if on_complete and not audio_manager.should_stop:
                on_complete()

tts_engine = TextToSpeech()
