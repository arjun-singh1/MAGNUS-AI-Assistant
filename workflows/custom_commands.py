import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from tools.registry import registry
from permissions.manager import PermissionLevel
from app.config import config

class WorkflowManager:
    """Manages custom multi-step command macros and workflows."""
    def __init__(self, workflow_file: Optional[Path] = None):
        self.workflow_file = workflow_file or (config.data_dir / "workflows" / "custom_workflows.json")
        self.workflow_file.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self):
        if self.workflow_file.exists():
            try:
                with open(self.workflow_file, "r", encoding="utf-8") as f:
                    self.workflows = json.load(f)
            except Exception:
                self.workflows = self._default_workflows()
        else:
            self.workflows = self._default_workflows()
            self._save()

    def _save(self):
        with open(self.workflow_file, "w", encoding="utf-8") as f:
            json.dump(self.workflows, f, indent=2)

    def _default_workflows(self) -> Dict[str, Any]:
        return {
            "prepare_workspace": {
                "name": "prepare_workspace",
                "description": "Prepares development workspace by opening VS Code, Terminal, and Chrome.",
                "triggers": ["prepare my workspace", "start coding", "coding setup"],
                "steps": [
                    {"tool": "open_application", "arguments": {"app_name": "code"}},
                    {"tool": "open_application", "arguments": {"app_name": "powershell"}},
                    {"tool": "open_application", "arguments": {"app_name": "chrome"}},
                ]
            },
            "trading_setup": {
                "name": "trading_setup",
                "description": "Opens TradingView, financial news, and trading charts.",
                "triggers": ["start my trading setup", "open trading"],
                "steps": [
                    {"tool": "open_url", "arguments": {"url": "https://www.tradingview.com"}},
                    {"tool": "open_url", "arguments": {"url": "https://finance.yahoo.com"}},
                ]
            }
        }

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        # Check by name or matching trigger phrase
        clean = name.lower().strip()
        if clean in self.workflows:
            return self.workflows[clean]
        for wf in self.workflows.values():
            if clean in [t.lower() for t in wf.get("triggers", [])]:
                return wf
        return None

    def save(self, name: str, description: str, steps: List[Dict[str, Any]], triggers: List[str] = None):
        self.workflows[name] = {
            "name": name,
            "description": description,
            "triggers": triggers or [name],
            "steps": steps
        }
        self._save()

    def list_all(self) -> Dict[str, Any]:
        return self.workflows

workflow_manager = WorkflowManager()

@registry.register(
    name="run_workflow",
    description="Execute a predefined multi-step custom workflow (e.g. 'prepare_workspace', 'trading_setup').",
    parameters={
        "type": "object",
        "properties": {
            "workflow_name": {"type": "string", "description": "Name or trigger of the workflow to run"}
        },
        "required": ["workflow_name"]
    },
    permission_level=PermissionLevel.SAFE
)
def run_workflow(workflow_name: str) -> Dict[str, Any]:
    wf = workflow_manager.get(workflow_name)
    if not wf:
        return {"status": "not_found", "message": f"Workflow '{workflow_name}' not found."}

    results = []
    for step in wf.get("steps", []):
        tool_name = step.get("tool")
        args = step.get("arguments", {})
        res = registry.execute(tool_name, args)
        results.append({
            "tool": tool_name,
            "success": res.success,
            "result": res.content
        })

    return {
        "status": "success",
        "workflow": wf["name"],
        "steps_executed": len(results),
        "details": results
    }

@registry.register(
    name="save_workflow",
    description="Save a new custom multi-step workflow sequence.",
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Unique workflow name identifier"},
            "description": {"type": "string", "description": "Short explanation of the workflow"},
            "steps": {
                "type": "array",
                "items": {"type": "object"},
                "description": "List of steps, each with 'tool' and 'arguments' properties"
            },
            "triggers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Voice phrases that trigger this workflow"
            }
        },
        "required": ["name", "steps"]
    },
    permission_level=PermissionLevel.SAFE
)
def save_workflow(name: str, steps: List[Dict[str, Any]], description: str = "", triggers: List[str] = None) -> Dict[str, Any]:
    workflow_manager.save(name, description, steps, triggers)
    return {"status": "success", "message": f"Workflow '{name}' saved successfully."}

@registry.register(
    name="list_workflows",
    description="List all available custom workflows and macros.",
    parameters={"type": "object", "properties": {}},
    permission_level=PermissionLevel.SAFE
)
def list_workflows() -> Dict[str, Any]:
    return {"status": "success", "workflows": workflow_manager.list_all()}
