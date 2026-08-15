from typing import Dict, Any, Optional
from tools.registry import registry
from permissions.manager import PermissionLevel
from memory.storage import memory_storage

@registry.register(
    name="remember_preference",
    description="Save a persistent preference, fact, or project information (e.g. 'main coding project is Market Data Engine', 'preferred browser is Chrome').",
    parameters={
        "type": "object",
        "properties": {
            "key": {"type": "string", "description": "Short identifier or label (e.g. 'main_project', 'favorite_music')"},
            "value": {"type": "string", "description": "The information to remember"},
            "category": {"type": "string", "description": "Category: general, project, preference, command", "default": "general"}
        },
        "required": ["key", "value"]
    },
    permission_level=PermissionLevel.SAFE
)
def remember_preference(key: str, value: str, category: str = "general") -> Dict[str, Any]:
    res = memory_storage.set(key, value, category)
    return {"status": "success", "message": f"I will remember that your {key} is '{value}'."}

@registry.register(
    name="recall_memory",
    description="Retrieve a previously remembered fact, user preference, or project path.",
    parameters={
        "type": "object",
        "properties": {
            "key": {"type": "string", "description": "Identifier of the memory to look up"}
        },
        "required": ["key"]
    },
    permission_level=PermissionLevel.SAFE
)
def recall_memory(key: str) -> Dict[str, Any]:
    val = memory_storage.get(key)
    if val is not None:
        return {"status": "success", "key": key, "value": val}
    return {"status": "not_found", "message": f"No memory found for '{key}'."}

@registry.register(
    name="list_memories",
    description="List all currently stored memories, preferences, and customized details.",
    parameters={"type": "object", "properties": {}},
    permission_level=PermissionLevel.SAFE
)
def list_memories() -> Dict[str, Any]:
    memories = memory_storage.list_all()
    return {
        "status": "success",
        "count": len(memories),
        "memories": memories
    }

@registry.register(
    name="delete_memory",
    description="Delete a specific stored memory or preference.",
    parameters={
        "type": "object",
        "properties": {
            "key": {"type": "string", "description": "Identifier of the memory to delete"}
        },
        "required": ["key"]
    },
    permission_level=PermissionLevel.SAFE
)
def delete_memory(key: str) -> Dict[str, Any]:
    success = memory_storage.delete(key)
    if success:
        return {"status": "success", "message": f"Deleted memory '{key}'."}
    return {"status": "not_found", "message": f"Memory '{key}' was not found."}

@registry.register(
    name="clear_memories",
    description="Wipe all persistent memories (Requires confirmation).",
    parameters={"type": "object", "properties": {}},
    permission_level=PermissionLevel.CONFIRM
)
def clear_memories() -> Dict[str, Any]:
    memory_storage.clear()
    return {"status": "success", "message": "All memories have been cleared."}
