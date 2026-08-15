import sys
import time
import ctypes
from typing import Dict, Any, List, Union
from tools.registry import registry
from permissions.manager import PermissionLevel

# Virtual Key Codes on Windows
VK_MAP = {
    "backspace": 0x08,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "pause": 0x13,
    "capslock": 0x14,
    "escape": 0x1B,
    "esc": 0x1B,
    "space": 0x20,
    "pageup": 0x21,
    "pagedown": 0x22,
    "end": 0x23,
    "home": 0x24,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "printscreen": 0x2C,
    "insert": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "win": 0x5B,
    "windows": 0x5B,
    "cmd": 0x5B,
    "f1": 0x70,
    "f2": 0x71,
    "f3": 0x72,
    "f4": 0x73,
    "f5": 0x74,
    "f6": 0x75,
    "f7": 0x76,
    "f8": 0x77,
    "f9": 0x78,
    "f10": 0x79,
    "f11": 0x7A,
    "f12": 0x7B,
}

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

def _get_vk(key: str) -> int:
    k = key.lower().strip()
    if k in VK_MAP:
        return VK_MAP[k]
    if len(k) == 1:
        # Check standard ASCII uppercase / number
        char_code = ord(k.upper())
        return char_code
    return 0

def _press_key_code(vk: int):
    if sys.platform == "win32":
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)

def _release_key_code(vk: int):
    if sys.platform == "win32":
        ctypes.windll.user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)

def _send_unicode_char(char: str):
    """Send Unicode character via Windows SendInput/keybd_event."""
    if sys.platform == "win32":
        code = ord(char)
        ctypes.windll.user32.keybd_event(0, code, KEYEVENTF_UNICODE, 0)
        ctypes.windll.user32.keybd_event(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)

@registry.register(
    name="keyboard_type",
    description="Type a string of text into the currently focused window or text box.",
    parameters={
        "type": "object",
        "properties": {
            "text": {"type": "string", "description": "The exact text to type"},
            "interval": {"type": "number", "description": "Delay between keystrokes in seconds", "default": 0.01}
        },
        "required": ["text"]
    },
    permission_level=PermissionLevel.SAFE
)
def keyboard_type(text: str, interval: float = 0.01) -> Dict[str, Any]:
    if sys.platform == "win32":
        for char in text:
            _send_unicode_char(char)
            if interval > 0:
                time.sleep(interval)
        return {"status": "success", "typed_length": len(text)}
    return {"status": "unsupported_platform", "platform": sys.platform}

@registry.register(
    name="keyboard_press",
    description="Press and release a single key (e.g. 'enter', 'escape', 'tab', 'backspace', 'up', 'down', 'f5').",
    parameters={
        "type": "object",
        "properties": {
            "key": {"type": "string", "description": "Key name to press"}
        },
        "required": ["key"]
    },
    permission_level=PermissionLevel.SAFE
)
def keyboard_press(key: str) -> Dict[str, Any]:
    if sys.platform == "win32":
        vk = _get_vk(key)
        if vk:
            _press_key_code(vk)
            time.sleep(0.03)
            _release_key_code(vk)
            return {"status": "success", "key": key}
        else:
            # Fallback to unicode char
            _send_unicode_char(key)
            return {"status": "success", "key": key}
    return {"status": "unsupported_platform", "platform": sys.platform}

@registry.register(
    name="keyboard_hotkey",
    description="Execute a key combination shortcut (e.g. ['ctrl', 'l'], ['ctrl', 'c'], ['alt', 'tab'], ['win', 'r']).",
    parameters={
        "type": "object",
        "properties": {
            "keys": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of keys in order to press together, e.g. ['ctrl', 'a']"
            }
        },
        "required": ["keys"]
    },
    permission_level=PermissionLevel.SAFE
)
def keyboard_hotkey(keys: List[str]) -> Dict[str, Any]:
    if sys.platform == "win32":
        vk_list = [_get_vk(k) for k in keys]
        # Press in order
        for vk in vk_list:
            if vk:
                _press_key_code(vk)
                time.sleep(0.02)
        time.sleep(0.05)
        # Release in reverse order
        for vk in reversed(vk_list):
            if vk:
                _release_key_code(vk)
                time.sleep(0.02)
        return {"status": "success", "hotkey": "+".join(keys)}
    return {"status": "unsupported_platform", "platform": sys.platform}
