import re
import logging
from enum import Enum
from typing import Dict, Any, Optional, Set, Callable, Tuple

logger = logging.getLogger("MAGNUS.Permissions")

class PermissionLevel(str, Enum):
    SAFE = "safe"           # Can execute automatically
    CONFIRM = "confirm"     # Requires explicit user confirmation
    RESTRICTED = "restricted" # Blocked unless explicitly overridden in config

class PermissionManager:
    """Manages tool execution permissions, security guards, and human-in-the-loop confirmation."""
    
    def __init__(self):
        # Specific tool permission overrides
        self.tool_permissions: Dict[str, PermissionLevel] = {
            # Computer Tools
            "mouse_move": PermissionLevel.SAFE,
            "mouse_click": PermissionLevel.SAFE,
            "mouse_double_click": PermissionLevel.SAFE,
            "mouse_right_click": PermissionLevel.SAFE,
            "mouse_scroll": PermissionLevel.SAFE,
            "keyboard_type": PermissionLevel.SAFE,
            "keyboard_press": PermissionLevel.SAFE,
            "keyboard_hotkey": PermissionLevel.SAFE,
            "get_screen_size": PermissionLevel.SAFE,
            "take_screenshot": PermissionLevel.SAFE,
            "analyze_screen": PermissionLevel.SAFE,

            # System & App Tools
            "open_application": PermissionLevel.SAFE,
            "close_application": PermissionLevel.SAFE,
            "list_running_applications": PermissionLevel.SAFE,
            "focus_application": PermissionLevel.SAFE,

            # Filesystem Tools
            "list_files": PermissionLevel.SAFE,
            "search_files": PermissionLevel.SAFE,
            "read_file": PermissionLevel.SAFE,
            "create_file": PermissionLevel.SAFE,
            "write_file": PermissionLevel.SAFE,
            "create_directory": PermissionLevel.SAFE,
            "move_file": PermissionLevel.SAFE,
            "copy_file": PermissionLevel.SAFE,
            "rename_file": PermissionLevel.SAFE,
            "delete_file": PermissionLevel.CONFIRM, # Destruction requires confirmation

            # Terminal Tools
            "execute_command": PermissionLevel.CONFIRM, # Checked dynamically

            # Browser & Web Tools
            "open_url": PermissionLevel.SAFE,
            "search_web": PermissionLevel.SAFE,
            "read_webpage": PermissionLevel.SAFE,

            # Memory Tools
            "remember_preference": PermissionLevel.SAFE,
            "recall_memory": PermissionLevel.SAFE,
            "list_memories": PermissionLevel.SAFE,
            "delete_memory": PermissionLevel.SAFE,
            "clear_memories": PermissionLevel.CONFIRM,

            # Workflows
            "run_workflow": PermissionLevel.SAFE,
            "save_workflow": PermissionLevel.SAFE,
            "list_workflows": PermissionLevel.SAFE,
        }

        # Dangerous terminal command patterns
        self.dangerous_command_patterns = [
            r"\brmdir\s+/[sS]\b",
            r"\bdel\s+/[fF]\s+/[sS]\b",
            r"\bformat\b",
            r"\bdiskpart\b",
            r"\bshutdown\b",
            r"\breg\s+delete\b",
            r"\bnet\s+user\b",
            r"\bicacls\s+.*\/grant\b",
            r"\btakeown\b",
            r"\bSet-ExecutionPolicy\b",
            r"\bRemove-Item\s+-Recurse\s+-Force\b",
            r"\bClear-Disk\b",
            r"\bInitialize-Disk\b",
            r"\bDrop\s+Database\b",
            r"\bDROP\s+TABLE\b",
        ]

        # Pending confirmation state
        self.pending_confirmation: Optional[Dict[str, Any]] = None

    def get_permission_level(self, tool_name: str, arguments: Dict[str, Any]) -> PermissionLevel:
        """Evaluate permission level considering tool type and input arguments."""
        # 1. Terminal command evaluation
        if tool_name == "execute_command":
            cmd = arguments.get("command", "")
            for pattern in self.dangerous_command_patterns:
                if re.search(pattern, cmd, re.IGNORECASE):
                    logger.warning(f"Dangerous terminal command pattern detected: {cmd}")
                    return PermissionLevel.CONFIRM
            # Safe commands like dir, ls, git status, python --version can be safe or confirm
            safe_read_commands = [r"^(dir|ls|echo|git\s+status|python\s+--version|pip\s+list|pwd|whoami)\b"]
            for safe_p in safe_read_commands:
                if re.match(safe_p, cmd.strip(), re.IGNORECASE):
                    return PermissionLevel.SAFE
            return PermissionLevel.CONFIRM

        # 2. File deletion evaluation
        if tool_name == "delete_file":
            return PermissionLevel.CONFIRM

        # 3. Memory clear
        if tool_name == "clear_memories":
            return PermissionLevel.CONFIRM

        # Default lookup
        return self.tool_permissions.get(tool_name, PermissionLevel.SAFE)

    def request_confirmation(self, tool_name: str, arguments: Dict[str, Any], prompt_message: Optional[str] = None) -> Dict[str, Any]:
        """Store pending confirmation state."""
        if not prompt_message:
            if tool_name == "delete_file":
                prompt_message = f"I need your confirmation before deleting '{arguments.get('file_path')}'. Should I proceed?"
            elif tool_name == "execute_command":
                prompt_message = f"Command requires confirmation: `{arguments.get('command')}`. Do you want to execute it?"
            elif tool_name == "clear_memories":
                prompt_message = "This will erase all stored memories and preferences. Are you sure?"
            else:
                prompt_message = f"Action '{tool_name}' requires your approval to proceed. Should I continue?"

        self.pending_confirmation = {
            "tool_name": tool_name,
            "arguments": arguments,
            "prompt": prompt_message,
            "status": "pending"
        }
        return self.pending_confirmation

    def resolve_confirmation(self, approved: bool) -> Optional[Dict[str, Any]]:
        """Resolve pending confirmation with user response."""
        if not self.pending_confirmation:
            return None
        
        conf = self.pending_confirmation
        conf["status"] = "approved" if approved else "rejected"
        self.pending_confirmation = None
        return conf

    def sanitize_untrusted_input(self, text: str, source: str = "web") -> str:
        """Wrap untrusted third-party content (scraped web pages, files) to mitigate prompt injection."""
        return f"\n<UNTRUSTED_{source.upper()}_CONTENT>\n{text}\n</UNTRUSTED_{source.upper()}_CONTENT>\n"

permission_manager = PermissionManager()
