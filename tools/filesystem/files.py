import os
import shutil
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from tools.registry import registry
from permissions.manager import PermissionLevel

def _resolve_path(p: str) -> Path:
    """Resolve relative or desktop/download aliases."""
    raw = p.strip()
    if raw.lower().startswith("desktop"):
        return Path.home() / "Desktop" / raw[7:].lstrip("/\\")
    if raw.lower().startswith("downloads"):
        return Path.home() / "Downloads" / raw[9:].lstrip("/\\")
    if raw.lower().startswith("documents"):
        return Path.home() / "Documents" / raw[9:].lstrip("/\\")
    return Path(raw).expanduser().resolve()

@registry.register(
    name="list_files",
    description="List files and directories in a given directory path.",
    parameters={
        "type": "object",
        "properties": {
            "directory_path": {"type": "string", "description": "Target folder path (e.g. '.', 'Desktop', 'Downloads')", "default": "."},
            "recursive": {"type": "boolean", "description": "Whether to list recursively", "default": False},
            "max_items": {"type": "integer", "description": "Max entries to return", "default": 50}
        }
    },
    permission_level=PermissionLevel.SAFE
)
def list_files(directory_path: str = ".", recursive: bool = False, max_items: int = 50) -> Dict[str, Any]:
    target = _resolve_path(directory_path)
    if not target.exists():
        return {"status": "error", "message": f"Directory '{directory_path}' does not exist."}

    items = []
    try:
        if recursive:
            for root, dirs, files in os.walk(str(target)):
                for d in dirs:
                    items.append({"name": d, "type": "directory", "path": os.path.join(root, d)})
                for f in files:
                    p = os.path.join(root, f)
                    items.append({
                        "name": f,
                        "type": "file",
                        "path": p,
                        "size_bytes": os.path.getsize(p) if os.path.exists(p) else 0
                    })
                if len(items) >= max_items:
                    break
        else:
            for entry in os.scandir(str(target)):
                items.append({
                    "name": entry.name,
                    "type": "directory" if entry.is_dir() else "file",
                    "path": entry.path,
                    "size_bytes": entry.stat().st_size if entry.is_file() else None
                })
                if len(items) >= max_items:
                    break

        return {
            "status": "success",
            "directory": str(target),
            "total_found": len(items),
            "items": items[:max_items]
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@registry.register(
    name="search_files",
    description="Search for files by name, extension, or modification date (e.g. 'downloaded today', 'projects', '.pdf').",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search string or keyword in filename"},
            "directory_path": {"type": "string", "description": "Directory to search within", "default": "."},
            "extension": {"type": "string", "description": "Optional file extension filter, e.g. '.py', '.pdf'"},
            "modified_today": {"type": "boolean", "description": "Filter files modified in the last 24 hours", "default": False},
            "max_results": {"type": "integer", "description": "Maximum number of results to return", "default": 20}
        },
        "required": ["query"]
    },
    permission_level=PermissionLevel.SAFE
)
def search_files(
    query: str,
    directory_path: str = ".",
    extension: Optional[str] = None,
    modified_today: bool = False,
    max_results: int = 20
) -> Dict[str, Any]:
    target = _resolve_path(directory_path)
    if not target.exists():
        return {"status": "error", "message": f"Search path '{directory_path}' does not exist."}

    results = []
    q = query.lower().strip()
    now_ts = time.time()
    one_day_sec = 86400

    for root, _, files in os.walk(str(target)):
        for f in files:
            p = os.path.join(root, f)
            try:
                # Extension filter
                if extension and not f.lower().endswith(extension.lower()):
                    continue

                # Query filter
                if q and q not in f.lower() and q != "*":
                    continue

                # Date filter
                mtime = os.path.getmtime(p)
                if modified_today and (now_ts - mtime > one_day_sec):
                    continue

                results.append({
                    "name": f,
                    "path": p,
                    "size_bytes": os.path.getsize(p),
                    "modified_time": datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
                })

                if len(results) >= max_results:
                    break
            except Exception:
                continue
        if len(results) >= max_results:
            break

    return {
        "status": "success",
        "query": query,
        "results_count": len(results),
        "matches": results
    }

@registry.register(
    name="read_file",
    description="Read and return the text contents of a file.",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Path to the file to read"},
            "max_bytes": {"type": "integer", "description": "Maximum bytes to read", "default": 100000}
        },
        "required": ["file_path"]
    },
    permission_level=PermissionLevel.SAFE
)
def read_file(file_path: str, max_bytes: int = 100000) -> Dict[str, Any]:
    target = _resolve_path(file_path)
    if not target.exists() or not target.is_file():
        return {"status": "error", "message": f"File '{file_path}' not found."}

    try:
        with open(str(target), "r", encoding="utf-8", errors="replace") as f:
            content = f.read(max_bytes)
        return {
            "status": "success",
            "file_path": str(target),
            "content": content,
            "truncated": len(content) == max_bytes
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@registry.register(
    name="create_file",
    description="Create a new text file with optional content.",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Path of the new file"},
            "content": {"type": "string", "description": "Text content for the file", "default": ""}
        },
        "required": ["file_path"]
    },
    permission_level=PermissionLevel.SAFE
)
def create_file(file_path: str, content: str = "") -> Dict[str, Any]:
    target = _resolve_path(file_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(str(target), "w", encoding="utf-8") as f:
        f.write(content)
    return {"status": "success", "file_path": str(target), "bytes_written": len(content)}

@registry.register(
    name="write_file",
    description="Write or append text content to a file.",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Target file path"},
            "content": {"type": "string", "description": "Text to write"},
            "append": {"type": "boolean", "description": "Whether to append to existing file", "default": False}
        },
        "required": ["file_path", "content"]
    },
    permission_level=PermissionLevel.SAFE
)
def write_file(file_path: str, content: str, append: bool = False) -> Dict[str, Any]:
    target = _resolve_path(file_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with open(str(target), mode, encoding="utf-8") as f:
        f.write(content)
    return {"status": "success", "file_path": str(target), "mode": "appended" if append else "written"}

@registry.register(
    name="create_directory",
    description="Create a new directory/folder (e.g. on Desktop, Downloads, or project folder).",
    parameters={
        "type": "object",
        "properties": {
            "directory_path": {"type": "string", "description": "Path or folder name to create (e.g. 'Desktop/Projects')"}
        },
        "required": ["directory_path"]
    },
    permission_level=PermissionLevel.SAFE
)
def create_directory(directory_path: str) -> Dict[str, Any]:
    target = _resolve_path(directory_path)
    target.mkdir(parents=True, exist_ok=True)
    return {"status": "success", "directory_path": str(target)}

@registry.register(
    name="move_file",
    description="Move a file or folder from source to destination.",
    parameters={
        "type": "object",
        "properties": {
            "source": {"type": "string", "description": "Source path"},
            "destination": {"type": "string", "description": "Destination path"}
        },
        "required": ["source", "destination"]
    },
    permission_level=PermissionLevel.SAFE
)
def move_file(source: str, destination: str) -> Dict[str, Any]:
    src = _resolve_path(source)
    dst = _resolve_path(destination)
    if not src.exists():
        return {"status": "error", "message": f"Source '{source}' does not exist."}
    shutil.move(str(src), str(dst))
    return {"status": "success", "source": str(src), "destination": str(dst)}

@registry.register(
    name="copy_file",
    description="Copy a file or directory to a new location.",
    parameters={
        "type": "object",
        "properties": {
            "source": {"type": "string", "description": "Source path"},
            "destination": {"type": "string", "description": "Destination path"}
        },
        "required": ["source", "destination"]
    },
    permission_level=PermissionLevel.SAFE
)
def copy_file(source: str, destination: str) -> Dict[str, Any]:
    src = _resolve_path(source)
    dst = _resolve_path(destination)
    if not src.exists():
        return {"status": "error", "message": f"Source '{source}' does not exist."}
    if src.is_dir():
        shutil.copytree(str(src), str(dst))
    else:
        shutil.copy2(str(src), str(dst))
    return {"status": "success", "source": str(src), "destination": str(dst)}

@registry.register(
    name="rename_file",
    description="Rename a file or folder.",
    parameters={
        "type": "object",
        "properties": {
            "source": {"type": "string", "description": "Existing file path"},
            "new_name": {"type": "string", "description": "New filename or relative path"}
        },
        "required": ["source", "new_name"]
    },
    permission_level=PermissionLevel.SAFE
)
def rename_file(source: str, new_name: str) -> Dict[str, Any]:
    src = _resolve_path(source)
    if not src.exists():
        return {"status": "error", "message": f"File '{source}' does not exist."}
    dst = src.parent / new_name
    src.rename(dst)
    return {"status": "success", "old_path": str(src), "new_path": str(dst)}

@registry.register(
    name="delete_file",
    description="Delete a file or empty directory (Destructive action).",
    parameters={
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Path to the file or directory to delete"}
        },
        "required": ["file_path"]
    },
    permission_level=PermissionLevel.CONFIRM
)
def delete_file(file_path: str) -> Dict[str, Any]:
    target = _resolve_path(file_path)
    if not target.exists():
        return {"status": "error", "message": f"Target '{file_path}' does not exist."}

    if target.is_dir():
        shutil.rmtree(str(target))
    else:
        target.unlink()

    return {"status": "success", "deleted_path": str(target)}
