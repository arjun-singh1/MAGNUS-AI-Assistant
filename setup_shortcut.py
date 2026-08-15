import os
import sys
import subprocess
from pathlib import Path

def get_actual_desktop_path() -> Path:
    # Use PowerShell / Windows Shell to get true active Desktop path (handles OneDrive redirection)
    try:
        cmd = 'powershell -NoProfile -Command "[Environment]::GetFolderPath(\'Desktop\')"'
        res = subprocess.run(cmd, capture_output=True, text=True, shell=True)
        out = res.stdout.strip()
        if out and Path(out).exists():
            return Path(out)
    except Exception:
        pass
    
    # Fallback checks
    onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
    if onedrive_desktop.exists():
        return onedrive_desktop
    return Path.home() / "Desktop"

def create_desktop_shortcut():
    desktop = get_actual_desktop_path()
    target_bat = (Path(__file__).parent / "start.bat").resolve()
    shortcut_path = desktop / "MAGNUS AI.lnk"
    work_dir = Path(__file__).parent.resolve()
    
    ps_command = f"""
$WshShell = New-Object -comObject WScript.Shell;
$Shortcut = $WshShell.CreateShortcut('{str(shortcut_path)}');
$Shortcut.TargetPath = '{str(target_bat)}';
$Shortcut.WorkingDirectory = '{str(work_dir)}';
$Shortcut.Description = 'MAGNUS Intelligent Voice Assistant';
$Shortcut.Save();
"""
    try:
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_command], capture_output=True, text=True)
        if res.returncode == 0 and shortcut_path.exists():
            print(f"[+] Created Desktop shortcut: {shortcut_path}")
            return True
        else:
            print(f"[-] Could not create shortcut: {res.stderr}")
            return False
    except Exception as e:
        print(f"[-] Shortcut creation error: {e}")
        return False

if __name__ == "__main__":
    create_desktop_shortcut()
