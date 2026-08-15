import logging
from typing import Optional, Callable
from voice.audio import audio_manager

logger = logging.getLogger("MAGNUS.STT")

class SpeechToText:
    """Pluggable speech recognition interface supporting Web Speech, SpeechRecognition, and Windows native audio."""
    
    def __init__(self):
        self.is_listening = False

    def listen_once(self) -> Optional[str]:
        """Capture one speech utterance via microphone if SpeechRecognition is installed."""
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.Microphone() as source:
                logger.info("Listening for microphone input...")
                audio_manager.is_recording = True
                r.adjust_for_ambient_noise(source, duration=0.5)
                audio = r.listen(source, timeout=5, phrase_time_limit=10)
                audio_manager.is_recording = False
                text = r.recognize_google(audio)
                logger.info(f"Recognized voice: '{text}'")
                return text
        except ImportError:
            logger.debug("speech_recognition library not installed. Using UI / Web Speech API streaming.")
            return None
        except Exception as e:
            audio_manager.is_recording = False
            logger.debug(f"Audio recognition skipped/timed out: {e}")
            return None

stt_engine = SpeechToText()
