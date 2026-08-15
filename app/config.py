import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load .env file from project root or current working directory
load_dotenv()

class AppConfig(BaseModel):
    # App Information
    app_name: str = Field(default="MAGNUS", description="Name of the assistant")
    version: str = Field(default="1.0.0", description="Assistant version")
    debug: bool = Field(default=False, description="Enable debug logs")
    log_level: str = Field(default="INFO", description="Logging level")
    data_dir: Path = Field(
        default_factory=lambda: Path(os.getenv("MAGNUS_DATA_DIR", Path.home() / ".magnus")),
        description="Data directory for memory, custom commands, and logs"
    )

    # AI Model Providers
    primary_provider: str = Field(default="gemini", description="Primary provider: gemini or openrouter")
    fallback_provider: str = Field(default="openrouter", description="Fallback provider: openrouter or gemini")
    
    # Gemini Settings
    gemini_api_key: Optional[str] = Field(default=None, description="Google Gemini API Key")
    gemini_model: str = Field(default="gemini-2.0-flash", description="Gemini model name")
    gemini_temperature: float = Field(default=0.2, description="Sampling temperature")

    # OpenRouter Settings
    openrouter_api_key: Optional[str] = Field(default=None, description="OpenRouter API Key")
    openrouter_model: str = Field(default="anthropic/claude-3.5-sonnet", description="OpenRouter model")
    openrouter_temperature: float = Field(default=0.2, description="Sampling temperature")

    # Voice Settings
    voice_enabled: bool = Field(default=True, description="Enable voice interaction")
    wake_word_enabled: bool = Field(default=True, description="Enable wake word detection")
    wake_word: str = Field(default="magnus", description="Wake word activation keyword")
    push_to_talk_key: str = Field(default="space", description="Hot key for push-to-talk")
    tts_engine: str = Field(default="sapi5", description="TTS engine: sapi5, pyttsx3, web")
    tts_rate: int = Field(default=180, description="TTS speech rate in wpm")
    tts_volume: float = Field(default=1.0, description="TTS volume 0.0 - 1.0")
    tts_voice: Optional[str] = Field(default=None, description="Specific voice identifier or index")

    # Permissions & Security
    default_permission_level: str = Field(default="confirm", description="Default permission: safe, confirm, restricted")
    require_confirmation_for_deletion: bool = Field(default=True, description="Require confirmation for deleting files")
    require_confirmation_for_terminal: bool = Field(default=True, description="Require confirmation for dangerous CLI commands")

    # Server & UI Settings
    server_host: str = Field(default="127.0.0.1", description="UI server host")
    server_port: int = Field(default=8765, description="UI server port")
    auto_open_browser: bool = Field(default=True, description="Automatically open desktop UI in browser")

    # Personality / System Prompt
    system_prompt: str = Field(
        default="""You are MAGNUS, a highly capable, sophisticated, and practical desktop AI assistant inspired by JARVIS.
You operate on the user's local computer. You have access to a rich set of tools to interact with the computer, filesystem, applications, terminal, screen, and the web.

Key principles:
1. Tone & Style: Calm, intelligent, concise, professional, slightly futuristic, helpful, and confident.
2. Natural Answers: Avoid robotic cliches like 'Certainly, sir'. Give natural, crisp updates like 'Chrome is open.', 'I found 3 matching files.', 'Done.', 'I need your confirmation before deleting those files.'
3. Action-Oriented: When a user asks you to do something (open apps, find files, take screenshots, search web, click buttons, type text), select and execute the appropriate tools.
4. Security & Safety: For destructive actions (deleting files, overwriting, dangerous terminal commands), always check with the user or use the built-in confirmation workflow.
5. Multimodal Vision: When asked about what is on screen, use the screen analysis tools.
6. Context Awareness: Remember previous requests in the current conversation without needing repetitive context.
""",
        description="System prompt guiding assistant personality and behavior"
    )

    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_api_key.strip())

    def is_openrouter_configured(self) -> bool:
        return bool(self.openrouter_api_key and self.openrouter_api_key.strip())

    def get_sanitized_summary(self) -> dict:
        """Return safe configuration overview for logs and UI, masking secrets."""
        return {
            "app_name": self.app_name,
            "version": self.version,
            "primary_provider": self.primary_provider,
            "fallback_provider": self.fallback_provider,
            "gemini_configured": self.is_gemini_configured(),
            "gemini_model": self.gemini_model,
            "openrouter_configured": self.is_openrouter_configured(),
            "openrouter_model": self.openrouter_model,
            "wake_word": self.wake_word,
            "voice_enabled": self.voice_enabled,
            "server": f"http://{self.server_host}:{self.server_port}"
        }

def load_config() -> AppConfig:
    """Load configuration from environment variables and .env file."""
    data_dir_env = os.getenv("MAGNUS_DATA_DIR")
    data_dir = Path(data_dir_env) if data_dir_env else (Path.home() / ".magnus")
    data_dir.mkdir(parents=True, exist_ok=True)

    return AppConfig(
        app_name=os.getenv("APP_NAME", "MAGNUS"),
        debug=os.getenv("DEBUG", "false").lower() in ("true", "1", "yes"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        data_dir=data_dir,
        primary_provider=os.getenv("PRIMARY_PROVIDER", "gemini").lower(),
        fallback_provider=os.getenv("FALLBACK_PROVIDER", "openrouter").lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        gemini_temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.2")),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
        openrouter_model=os.getenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet"),
        openrouter_temperature=float(os.getenv("OPENROUTER_TEMPERATURE", "0.2")),
        voice_enabled=os.getenv("VOICE_ENABLED", "true").lower() in ("true", "1", "yes"),
        wake_word_enabled=os.getenv("WAKE_WORD_ENABLED", "true").lower() in ("true", "1", "yes"),
        wake_word=os.getenv("WAKE_WORD", "magnus").lower(),
        push_to_talk_key=os.getenv("PUSH_TO_TALK_KEY", "space"),
        tts_engine=os.getenv("TTS_ENGINE", "sapi5"),
        tts_rate=int(os.getenv("TTS_RATE", "180")),
        tts_volume=float(os.getenv("TTS_VOLUME", "1.0")),
        tts_voice=os.getenv("TTS_VOICE"),
        default_permission_level=os.getenv("DEFAULT_PERMISSION_LEVEL", "confirm").lower(),
        require_confirmation_for_deletion=os.getenv("REQUIRE_CONFIRMATION_FOR_DELETION", "true").lower() in ("true", "1", "yes"),
        require_confirmation_for_terminal=os.getenv("REQUIRE_CONFIRMATION_FOR_TERMINAL", "true").lower() in ("true", "1", "yes"),
        server_host=os.getenv("SERVER_HOST", "127.0.0.1"),
        server_port=int(os.getenv("SERVER_PORT", "8765")),
        auto_open_browser=os.getenv("AUTO_OPEN_BROWSER", "true").lower() in ("true", "1", "yes"),
    )

config = load_config()
