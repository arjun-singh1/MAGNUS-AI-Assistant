import sys
import time
import ctypes
from typing import Dict, Any, Tuple
from tools.registry import registry
from permissions.manager import PermissionLevel

# Windows API structures
class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

# Mouse event constants
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
WHEEL_DELTA = 120

def get_cursor_position() -> Tuple[int, int]:
    """Get the current (x, y) coordinates of the mouse cursor."""
    if sys.platform == "win32":
        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    return 0, 0

@registry.register(
    name="mouse_move",
    description="Move the mouse cursor to specific screen coordinates (x, y).",
    parameters={
        "type": "object",
        "properties": {
            "x": {"type": "integer", "description": "Target X coordinate"},
            "y": {"type": "integer", "description": "Target Y coordinate"},
            "smooth": {"type": "boolean", "description": "Whether to interpolate movement smoothly", "default": False}
        },
        "required": ["x", "y"]
    },
    permission_level=PermissionLevel.SAFE
)
def mouse_move(x: int, y: int, smooth: bool = False) -> Dict[str, Any]:
    if sys.platform == "win32":
        if smooth:
            curr_x, curr_y = get_cursor_position()
            steps = 15
            for i in range(1, steps + 1):
                interp_x = int(curr_x + (x - curr_x) * (i / steps))
                interp_y = int(curr_y + (y - curr_y) * (i / steps))
                ctypes.windll.user32.SetCursorPos(interp_x, interp_y)
                time.sleep(0.01)
        ctypes.windll.user32.SetCursorPos(int(x), int(y))
        return {"status": "success", "position": {"x": int(x), "y": int(y)}}
    return {"status": "unsupported_platform", "platform": sys.platform}

@registry.register(
    name="mouse_click",
    description="Click a mouse button (left, right, middle) at current position or specified coordinates.",
    parameters={
        "type": "object",
        "properties": {
            "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
            "x": {"type": "integer", "description": "Optional X coordinate to move to before clicking"},
            "y": {"type": "integer", "description": "Optional Y coordinate to move to before clicking"},
            "clicks": {"type": "integer", "default": 1, "description": "Number of clicks"}
        }
    },
    permission_level=PermissionLevel.SAFE
)
def mouse_click(button: str = "left", x: int = None, y: int = None, clicks: int = 1) -> Dict[str, Any]:
    if x is not None and y is not None:
        mouse_move(x, y)
        time.sleep(0.05)

    if sys.platform == "win32":
        down_flag, up_flag = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
        if button == "right":
            down_flag, up_flag = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
        elif button == "middle":
            down_flag, up_flag = MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP

        for _ in range(clicks):
            ctypes.windll.user32.mouse_event(down_flag, 0, 0, 0, 0)
            time.sleep(0.02)
            ctypes.windll.user32.mouse_event(up_flag, 0, 0, 0, 0)
            time.sleep(0.05)

        curr_x, curr_y = get_cursor_position()
        return {"status": "success", "button": button, "clicks": clicks, "position": {"x": curr_x, "y": curr_y}}
    return {"status": "unsupported_platform", "platform": sys.platform}

@registry.register(
    name="mouse_double_click",
    description="Perform a double left-click at current position or specified coordinates.",
    parameters={
        "type": "object",
        "properties": {
            "x": {"type": "integer", "description": "Optional X coordinate"},
            "y": {"type": "integer", "description": "Optional Y coordinate"}
        }
    },
    permission_level=PermissionLevel.SAFE
)
def mouse_double_click(x: int = None, y: int = None) -> Dict[str, Any]:
    return mouse_click(button="left", x=x, y=y, clicks=2)

@registry.register(
    name="mouse_right_click",
    description="Perform a right-click at current position or specified coordinates to open context menus.",
    parameters={
        "type": "object",
        "properties": {
            "x": {"type": "integer", "description": "Optional X coordinate"},
            "y": {"type": "integer", "description": "Optional Y coordinate"}
        }
    },
    permission_level=PermissionLevel.SAFE
)
def mouse_right_click(x: int = None, y: int = None) -> Dict[str, Any]:
    return mouse_click(button="right", x=x, y=y, clicks=1)

@registry.register(
    name="mouse_scroll",
    description="Scroll the mouse wheel up or down.",
    parameters={
        "type": "object",
        "properties": {
            "amount": {"type": "integer", "description": "Scroll amount (positive for up, negative for down)", "default": -3}
        },
        "required": ["amount"]
    },
    permission_level=PermissionLevel.SAFE
)
def mouse_scroll(amount: int = -3) -> Dict[str, Any]:
    if sys.platform == "win32":
        delta = amount * WHEEL_DELTA
        ctypes.windll.user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, delta, 0)
        return {"status": "success", "scrolled": amount}
    return {"status": "unsupported_platform", "platform": sys.platform}
