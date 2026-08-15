import inspect
import json
import logging
from typing import Dict, Any, Callable, List, Optional
from models.base import ToolDefinition, ToolResult
from permissions.manager import permission_manager, PermissionLevel

logger = logging.getLogger("MAGNUS.ToolRegistry")

class Tool:
    """Represents an executable tool registered in MAGNUS."""
    def __init__(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        handler: Callable[..., Any],
        permission_level: PermissionLevel = PermissionLevel.SAFE
    ):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.handler = handler
        self.permission_level = permission_level

    def to_definition(self) -> ToolDefinition:
        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=self.parameters
        )

    def execute(self, arguments: Dict[str, Any]) -> ToolResult:
        try:
            # Inspect handler parameters to pass correctly
            sig = inspect.signature(self.handler)
            bound_args = {}
            for param_name, param in sig.parameters.items():
                if param_name in arguments:
                    bound_args[param_name] = arguments[param_name]
                elif param.default is not inspect.Parameter.empty:
                    bound_args[param_name] = param.default
                else:
                    # Missing parameter, pass None or let function handle
                    bound_args[param_name] = None

            result = self.handler(**bound_args)

            # Format result string
            if isinstance(result, (dict, list)):
                content_str = json.dumps(result, indent=2)
            else:
                content_str = str(result)

            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=content_str,
                success=True,
                data=result if isinstance(result, dict) else {"result": result}
            )
        except Exception as e:
            logger.error(f"Error executing tool '{self.name}': {e}", exc_info=True)
            return ToolResult(
                tool_call_id="",
                name=self.name,
                content=f"Error executing {self.name}: {str(e)}",
                success=False,
                error=str(e)
            )

class ToolRegistry:
    """Central registry of all available tools across computer, system, filesystem, terminal, web."""
    def __init__(self):
        self.tools: Dict[str, Tool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        permission_level: PermissionLevel = PermissionLevel.SAFE
    ):
        """Decorator to register a function as a MAGNUS tool."""
        def decorator(func: Callable):
            tool = Tool(
                name=name,
                description=description,
                parameters=parameters,
                handler=func,
                permission_level=permission_level
            )
            self.tools[name] = tool
            # Also register default permission in permission manager
            permission_manager.tool_permissions[name] = permission_level
            return func
        return decorator

    def get(self, name: str) -> Optional[Tool]:
        return self.tools.get(name)

    def get_all_definitions(self) -> List[ToolDefinition]:
        return [tool.to_definition() for tool in self.tools.values()]

    def list_tool_names(self) -> List[str]:
        return list(self.tools.keys())

    def execute(self, name: str, arguments: Dict[str, Any], tool_call_id: str = "") -> ToolResult:
        tool = self.get(name)
        if not tool:
            return ToolResult(
                tool_call_id=tool_call_id,
                name=name,
                content=f"Tool '{name}' not found in registry.",
                success=False,
                error="ToolNotFound"
            )

        res = tool.execute(arguments)
        res.tool_call_id = tool_call_id
        return res

# Global registry instance
registry = ToolRegistry()
