import re
from typing import Optional, Dict, Any, Tuple
from workflows.custom_commands import workflow_manager

class IntentRouter:
    """Fast-path intent classifier for instant interruptions, confirmations, and workflow triggers."""

    STOP_PHRASES = {
        "stop", "cancel", "pause", "never mind", "nevermind",
        "magnus stop", "magnus cancel", "abort", "shut up", "halt"
    }

    CONFIRM_YES_PHRASES = {
        "yes", "yeah", "yep", "sure", "proceed", "confirm", "go ahead",
        "do it", "ok", "okay", "approve"
    }

    CONFIRM_NO_PHRASES = {
        "no", "nope", "cancel", "deny", "abort", "don't", "dont",
        "stop", "never mind", "reject"
    }

    def _normalize_text(self, text: str) -> str:
        # Lowercase, strip surrounding whitespace and internal punctuation
        cleaned = re.sub(r"[^\w\s]", " ", text.lower())
        return " ".join(cleaned.split())

    def check_stop_command(self, text: str) -> bool:
        norm = self._normalize_text(text)
        if norm in self.STOP_PHRASES:
            return True
        # Also check if ends with stop / cancel
        if norm.endswith(" stop") or norm.endswith(" cancel") or norm.endswith(" halt"):
            return True
        return False

    def check_confirmation_response(self, text: str) -> Optional[bool]:
        """Returns True if user confirmed, False if user rejected, None if not a clear confirmation."""
        norm = self._normalize_text(text)
        if norm in self.CONFIRM_YES_PHRASES:
            return True
        if norm in self.CONFIRM_NO_PHRASES:
            return False
        return None

    def match_custom_workflow(self, text: str) -> Optional[Dict[str, Any]]:
        norm = self._normalize_text(text)
        # Strip wake word if present
        clean = re.sub(r"^magnus\s*", "", norm).strip()
        return workflow_manager.get(clean)

intent_router = IntentRouter()
