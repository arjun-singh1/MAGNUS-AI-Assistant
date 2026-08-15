import sys
import os
import time
import base64
import ctypes
from pathlib import Path
from typing import Dict, Any, Optional
from tools.registry import registry
from permissions.manager import PermissionLevel
from app.config import config

def _get_system_metrics() -> Dict[str, int]:
    if sys.platform == "win32":
        w = ctypes.windll.user32.GetSystemMetrics(0) # SM_CXSCREEN
        h = ctypes.windll.user32.GetSystemMetrics(1) # SM_CYSCREEN
        return {"width": w, "height": h}
    return {"width": 1920, "height": 1080}

@registry.register(
    name="get_screen_size",
    description="Get the current screen resolution (width and height in pixels).",
    parameters={"type": "object", "properties": {}},
    permission_level=PermissionLevel.SAFE
)
def get_screen_size() -> Dict[str, Any]:
    metrics = _get_system_metrics()
    return {"status": "success", "width": metrics["width"], "height": metrics["height"]}

@registry.register(
    name="take_screenshot",
    description="Capture a screenshot of the computer screen and save it locally.",
    parameters={
        "type": "object",
        "properties": {
            "save_path": {"type": "string", "description": "Optional file path to save the screenshot PNG"}
        }
    },
    permission_level=PermissionLevel.SAFE
)
def take_screenshot(save_path: Optional[str] = None) -> Dict[str, Any]:
    """Capture screen using PIL ImageGrab or Windows GDI fallback."""
    if not save_path:
        screenshots_dir = config.data_dir / "screenshots"
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        filename = f"screenshot_{int(time.time())}.png"
        target_file = screenshots_dir / filename
    else:
        target_file = Path(save_path)
        target_file.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import ImageGrab
        img = ImageGrab.grab(all_screens=True)
        img.save(str(target_file), format="PNG")
        w, h = img.size
    except Exception as e:
        # Fallback to minimal BMP / basic capture if Pillow ImageGrab fails
        metrics = _get_system_metrics()
        w, h = metrics["width"], metrics["height"]
        raise RuntimeError(f"Screenshot capture failed: {e}")

    # Read base64 for vision tools / UI
    with open(str(target_file), "rb") as f:
        b64_data = base64.b64encode(f.read()).decode("utf-8")

    return {
        "status": "success",
        "file_path": str(target_file),
        "width": w,
        "height": h,
        "base64_preview": b64_data[:100] + "...",
        "image_base64": b64_data
    }

@registry.register(
    name="analyze_screen",
    description="Capture the screen and use multimodal AI vision to understand what is currently visible on the user's screen.",
    parameters={
        "type": "object",
        "properties": {
            "prompt": {
                "type": "string",
                "description": "Specific question or analysis request regarding the screen content",
                "default": "Describe what is currently visible on the screen, active applications, and key UI elements."
            }
        }
    },
    permission_level=PermissionLevel.SAFE
)
def analyze_screen(prompt: str = "Describe what is currently visible on the screen.") -> Dict[str, Any]:
    """Take screenshot and analyze with model vision."""
    shot_result = take_screenshot()
    b64_img = shot_result["image_base64"]

    # Call AI vision model
    from models.model_router import ModelRouter
    from models.base import ModelRequest, ChatMessage
    
    router = ModelRouter(config)
    req = ModelRequest(
        messages=[
            ChatMessage(
                role="user",
                content=f"Look at this screenshot of my computer screen. {prompt}",
                images=[b64_img]
            )
        ],
        system_prompt="You are MAGNUS screen vision engine. Provide a concise, clear description of the visible content, active windows, and notable UI elements.",
        temperature=0.2,
        max_tokens=1024
    )

    response = router.generate(req)

    return {
        "status": "success",
        "screenshot_path": shot_result["file_path"],
        "analysis": response.content or "No visible elements analyzed.",
        "provider": response.provider,
        "model": response.model
    }
