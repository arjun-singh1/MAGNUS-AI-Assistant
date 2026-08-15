import subprocess
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from tools.registry import registry
from permissions.manager import PermissionLevel

@registry.register(
    name="execute_command",
    description="Execute a terminal command or script in PowerShell/Command Prompt and return standard output and exit code.",
    parameters={
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The exact shell command to execute"},
            "cwd": {"type": "string", "description": "Working directory for execution", "default": "."},
            "timeout": {"type": "integer", "description": "Command execution timeout in seconds", "default": 30}
        },
        "required": ["command"]
    },
    permission_level=PermissionLevel.CONFIRM
)
def execute_command(command: str, cwd: str = ".", timeout: int = 30) -> Dict[str, Any]:
    work_dir = Path(cwd).expanduser().resolve()
    if not work_dir.exists():
        work_dir = Path.cwd()

    shell_cmd = command
    # Use PowerShell by default on Windows
    executable = "powershell.exe" if sys.platform == "win32" else "/bin/bash"

    try:
        if sys.platform == "win32":
            process = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                cwd=str(work_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )
        else:
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=str(work_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace"
            )

        stdout, stderr = process.communicate(timeout=timeout)
        exit_code = process.returncode

        return {
            "status": "success" if exit_code == 0 else "failed",
            "exit_code": exit_code,
            "stdout": stdout.strip(),
            "stderr": stderr.strip(),
            "command": command,
            "cwd": str(work_dir)
        }
    except subprocess.TimeoutExpired:
        process.kill()
        return {
            "status": "timeout",
            "exit_code": -1,
            "stdout": "",
            "stderr": f"Command timed out after {timeout} seconds.",
            "command": command
        }
    except Exception as e:
        return {
            "status": "error",
            "exit_code": -1,
            "stdout": "",
            "stderr": str(e),
            "command": command
        }
