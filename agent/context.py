import time
from typing import List, Optional, Dict, Any
from models.base import ChatMessage, ToolCall

class ConversationContext:
    """Maintains short-term conversational history, active task context, and token window."""
    def __init__(self, max_history_turns: int = 12):
        self.max_history_turns = max_history_turns
        self.messages: List[ChatMessage] = []
        self.session_id: str = f"session_{int(time.time())}"
        self.active_task: Optional[str] = None
        self.pending_confirmation: Optional[Dict[str, Any]] = None

    def add_user_message(self, text: str, images: Optional[List[str]] = None) -> ChatMessage:
        msg = ChatMessage(role="user", content=text, images=images)
        self.messages.append(msg)
        self._trim_history()
        return msg

    def add_assistant_message(self, text: Optional[str] = None, tool_calls: Optional[List[ToolCall]] = None) -> ChatMessage:
        msg = ChatMessage(role="assistant", content=text, tool_calls=tool_calls)
        self.messages.append(msg)
        self._trim_history()
        return msg

    def add_tool_result(self, tool_name: str, result_content: str, tool_call_id: str = "") -> ChatMessage:
        msg = ChatMessage(role="tool", name=tool_name, content=result_content, tool_call_id=tool_call_id)
        self.messages.append(msg)
        self._trim_history()
        return msg

    def _trim_history(self):
        """Keep recent turns within bounds to avoid token bloat."""
        if len(self.messages) > self.max_history_turns * 2:
            self.messages = self.messages[-(self.max_history_turns * 2):]

    def clear(self):
        self.messages = []
        self.active_task = None
        self.pending_confirmation = None

    def get_messages(self) -> List[ChatMessage]:
        return list(self.messages)
