import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.config import config

class MemoryStorage:
    """Manages persistent JSON storage for user preferences, facts, and project paths."""
    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or (config.data_dir / "memory" / "memories.json")
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.enabled = True
        self._load()

    def _load(self):
        if self.storage_path.exists():
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                self.data = {"preferences": {}, "metadata": {"enabled": True}}
        else:
            self.data = {"preferences": {}, "metadata": {"enabled": True}}
            self._save()

    def _save(self):
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def set(self, key: str, value: Any, category: str = "general") -> Dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled", "message": "Memory is currently disabled."}
        
        self.data["preferences"][key] = {
            "value": value,
            "category": category,
            "updated_at": time.time()
        }
        self._save()
        return {"status": "success", "key": key, "value": value}

    def get(self, key: str) -> Optional[Any]:
        if not self.enabled:
            return None
        pref = self.data["preferences"].get(key)
        return pref.get("value") if pref else None

    def list_all(self) -> Dict[str, Any]:
        if not self.enabled:
            return {}
        return self.data.get("preferences", {})

    def delete(self, key: str) -> bool:
        if key in self.data["preferences"]:
            del self.data["preferences"][key]
            self._save()
            return True
        return False

    def clear(self):
        self.data["preferences"] = {}
        self._save()

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        self.data["metadata"]["enabled"] = enabled
        self._save()

memory_storage = MemoryStorage()
