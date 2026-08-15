import sys
import os
import subprocess
import logging
import ctypes
from typing import Dict, Any, List, Optional
import psutil
from tools.registry import registry
from permissions.manager import PermissionLevel

logger = logging.getLogger("MAGNUS.Applications")

# Common Windows App aliases and startup commands
COMMON_APPS = {
    "chrome": ["chrome", "google-chrome", "chrome.exe"],
    "google chrome": ["chrome", "google-chrome", "chrome.exe"],
    "vscode": ["code", "code.cmd", "code.exe"],
    "vs code": ["code", "code.cmd", "code.exe"],
    "visual studio code": ["code", "code.cmd", "code.exe"],
    "code": ["code", "code.cmd", "code.exe"],
    "notepad": ["notepad.exe", "notepad"],
    "calculator": ["calc.exe", "calculator:"],
    "calc": ["calc.exe"],
    "spotify": ["spotify", "spotify.exe", "spotify:"],
    "explorer": ["explorer.exe", "explorer"],
    "file explorer": ["explorer.exe", "explorer"],
    "terminal": ["wt.exe", "powershell.exe", "cmd.exe"],
    "powershell": ["powershell.exe"],
    "cmd": ["cmd.exe"],
    "edge": ["msedge.exe", "microsoft-edge:"],
    "microsoft edge": ["msedge.exe", "microsoft-edge:"],
    "task manager": ["taskmgr.exe"],
    "settings": ["ms-settings:"],
}

def _find_windows_shortcut(name: str) -> Optional[str]:
    """Search Windows Start Menu program shortcuts for an application."""
    if sys.platform != "win32":
        return None
    
    search_dirs = [
        os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs")
    ]

    target = name.lower()
    for base_dir in search_dirs:
        if os.path.exists(base_dir):
            for root, _, files in os.walk(base_dir):
                for f in files:
                    if f.lower().endswith(".lnk") and target in f.lower():
                        return os.path.join(root, f)
    return None

@registry.register(
    name="open_application",
    description="Launch or open an installed desktop application (e.g. Chrome, VS Code, Notepad, Spotify, Calculator, Terminal).",
    parameters={
        "type": "object",
        "properties": {
            "app_name": {
                "type": "string",
                "description": "Name or alias of the application to open, e.g. 'chrome', 'vscode', 'notepad'"
            },
            "args": {
                "type": "string",
                "description": "Optional command line arguments or file path to open with the application"
            }
        },
        "required": ["app_name"]
    },
    permission_level=PermissionLevel.SAFE
)
def open_application(app_name: str, args: Optional[str] = None) -> Dict[str, Any]:
    norm_name = app_name.strip().lower()
    
    # 1. Check known aliases
    candidates = COMMON_APPS.get(norm_name, [norm_name])
    for cand in candidates:
        try:
            if sys.platform == "win32":
                if cand.endswith(":"):
                    # URI protocol
                    os.system(f"start {cand}")
                    return {"status": "success", "app": app_name, "method": "uri_protocol"}
                
                cmd = f"start {cand}"
                if args:
                    cmd += f" {args}"
                
                # Try shell execution
                res = subprocess.Popen(cmd, shell=True)
                return {"status": "success", "app": app_name, "command": cand}
        except Exception as e:
            logger.debug(f"Candidate '{cand}' failed: {e}")

    # 2. Check start menu shortcuts
    shortcut_path = _find_windows_shortcut(norm_name)
    if shortcut_path and sys.platform == "win32":
        try:
            os.startfile(shortcut_path)
            return {"status": "success", "app": app_name, "path": shortcut_path}
        except Exception as e:
            logger.debug(f"Startfile failed for shortcut {shortcut_path}: {e}")

    # 3. Direct startfile / shell launch
    try:
        if sys.platform == "win32":
            os.system(f"start {norm_name}")
            return {"status": "success", "app": app_name}
    except Exception as e:
        return {"status": "error", "message": f"Could not launch application '{app_name}': {str(e)}"}

    return {"status": "error", "message": f"Application '{app_name}' could not be located on this system."}

@registry.register(
    name="list_running_applications",
    description="List currently running desktop applications and visible windows.",
    parameters={"type": "object", "properties": {}},
    permission_level=PermissionLevel.SAFE
)
def list_running_applications() -> Dict[str, Any]:
    apps = []
    seen_names = set()

    for proc in psutil.process_iter(["pid", "name", "exe"]):
        try:
            name = proc.info["name"]
            if name and name not in seen_names:
                # Filter out raw background system services
                if not name.lower().startswith("svchost") and not name.lower().startswith("system"):
                    seen_names.add(name)
                    apps.append({
                        "name": name,
                        "pid": proc.info["pid"]
                    })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return {
        "status": "success",
        "count": len(apps),
        "applications": apps[:35] # Top 35 active processes
    }

@registry.register(
    name="close_application",
    description="Close or terminate a running application by name or process ID.",
    parameters={
        "type": "object",
        "properties": {
            "app_name": {"type": "string", "description": "Name of the application or executable (e.g. 'notepad.exe', 'chrome')"}
        },
        "required": ["app_name"]
    },
    permission_level=PermissionLevel.SAFE
)
def close_application(app_name: str) -> Dict[str, Any]:
    target = app_name.lower().replace(".exe", "")
    closed = 0

    for proc in psutil.process_iter(["pid", "name"]):
        try:
            p_name = (proc.info["name"] or "").lower()
            if target in p_name:
                proc.terminate()
                closed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if closed > 0:
        return {"status": "success", "closed_instances": closed, "target": app_name}
    return {"status": "not_found", "message": f"No running application matching '{app_name}' was found."}

@registry.register(
    name="focus_application",
    description="Bring a running application window to the foreground and focus it.",
    parameters={
        "type": "object",
        "properties": {
            "app_name": {"type": "string", "description": "Name or title substring of the application window to focus"}
        },
        "required": ["app_name"]
    },
    permission_level=PermissionLevel.SAFE
)
def focus_application(app_name: str) -> Dict[str, Any]:
    if sys.platform != "win32":
        return {"status": "unsupported_platform"}

    target = app_name.lower()
    matched_hwnds = []

    def enum_windows_callback(hwnd, extra):
        if ctypes.windll.user32.IsWindowVisible(hwnd):
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                title = buff.value.lower()
                if target in title:
                    matched_hwnds.append((hwnd, buff.value))
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)
    cb = WNDENUMPROC(enum_windows_callback)
    ctypes.windll.user32.EnumWindows(cb, 0)

    if matched_hwnds:
        hwnd, title = matched_hwnds[0]
        # ShowWindow SW_RESTORE = 9
        ctypes.windll.user32.ShowWindow(hwnd, 9)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
        return {"status": "success", "window_title": title, "hwnd": hwnd}

    return {"status": "not_found", "message": f"No active window found matching '{app_name}'."}
