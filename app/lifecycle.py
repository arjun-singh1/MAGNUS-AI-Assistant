import logging
import os
import sys
import atexit
import signal
from pathlib import Path
from typing import Dict, Any
from app.config import AppConfig, config

class SensitiveDataFilter(logging.Filter):
    """Filter that masks API keys and sensitive tokens from log outputs."""
    def __init__(self, secrets_to_mask: list = None):
        super().__init__()
        self.secrets = [s for s in (secrets_to_mask or []) if s and len(s) > 4]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            for secret in self.secrets:
                if secret in record.msg:
                    masked = secret[:3] + "..." + secret[-3:]
                    record.msg = record.msg.replace(secret, masked)
        return True

def setup_logging(app_config: AppConfig) -> logging.Logger:
    """Initialize structured logging for MAGNUS with sensitive key masking."""
    log_dir = app_config.data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "magnus.log"

    level = logging.DEBUG if app_config.debug else getattr(logging, app_config.log_level.upper(), logging.INFO)
    
    # Configure root logger
    logger = logging.getLogger("MAGNUS")
    logger.setLevel(level)
    logger.handlers.clear()

    # Formatter
    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    # File Handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    # Sensitive data filter
    secrets = []
    if app_config.gemini_api_key:
        secrets.append(app_config.gemini_api_key)
    if app_config.openrouter_api_key:
        secrets.append(app_config.openrouter_api_key)
    
    sec_filter = SensitiveDataFilter(secrets)
    console_handler.addFilter(sec_filter)
    file_handler.addFilter(sec_filter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger

class AppLifecycle:
    """Manages application lifecycle, health checks, and shutdown callbacks."""
    def __init__(self, app_config: AppConfig):
        self.config = app_config
        self.logger = setup_logging(app_config)
        self.shutdown_hooks = []
        self._register_signals()

    def _register_signals(self):
        atexit.register(self.shutdown)
        try:
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
        except Exception:
            pass

    def _signal_handler(self, signum, frame):
        self.logger.info(f"Received signal {signum}. Initiating graceful shutdown...")
        self.shutdown()
        sys.exit(0)

    def register_shutdown_hook(self, callback):
        """Register cleanup functions to execute on termination."""
        self.shutdown_hooks.append(callback)

    def startup_checks(self) -> Dict[str, Any]:
        """Perform pre-flight sanity checks."""
        self.logger.info("=" * 60)
        self.logger.info(f"Initializing {self.config.app_name} v{self.config.version}")
        self.logger.info(f"Operating System: {sys.platform} | Python: {sys.version.split()[0]}")
        self.logger.info("=" * 60)

        # Validate directories
        self.config.data_dir.mkdir(parents=True, exist_ok=True)
        (self.config.data_dir / "screenshots").mkdir(parents=True, exist_ok=True)
        (self.config.data_dir / "memory").mkdir(parents=True, exist_ok=True)
        (self.config.data_dir / "workflows").mkdir(parents=True, exist_ok=True)

        summary = self.config.get_sanitized_summary()
        self.logger.info(f"Primary AI Provider: {summary['primary_provider']} (Model: {summary['gemini_model'] if summary['primary_provider'] == 'gemini' else summary['openrouter_model']})")
        self.logger.info(f"Fallback AI Provider: {summary['fallback_provider']}")
        self.logger.info(f"Gemini configured: {summary['gemini_configured']}")
        self.logger.info(f"OpenRouter configured: {summary['openrouter_configured']}")
        self.logger.info(f"Voice Enabled: {summary['voice_enabled']} | Wake Word: '{summary['wake_word']}'")
        
        if not summary['gemini_configured'] and not summary['openrouter_configured']:
            self.logger.warning("No API keys detected for Gemini or OpenRouter in .env. Assistant will run in local simulation/test mode unless keys are provided.")

        return summary

    def shutdown(self):
        """Execute all registered shutdown hooks."""
        self.logger.info(f"Shutting down {self.config.app_name}...")
        for hook in reversed(self.shutdown_hooks):
            try:
                hook()
            except Exception as e:
                self.logger.error(f"Error during shutdown hook: {e}")
        self.logger.info("Shutdown complete. Goodbye.")

lifecycle = AppLifecycle(config)
logger = lifecycle.logger
