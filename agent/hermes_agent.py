import time
import logging
import threading
from typing import Optional, Dict, Any, List, Callable
from app.config import AppConfig, config
from models.base import ModelRequest, ModelResponse, ChatMessage, ToolCall, ToolResult
from models.model_router import ModelRouter
from tools.registry import ToolRegistry, registry
from permissions.manager import PermissionManager, PermissionLevel, permission_manager
from agent.context import ConversationContext
from agent.planner import TaskPlanner, SystemState
from agent.router import intent_router
from memory.storage import memory_storage

# Import all tool modules so decorators register them
import tools.computer.mouse
import tools.computer.keyboard
import tools.computer.screen
import tools.system.applications
import tools.filesystem.files
import tools.terminal.terminal
import tools.browser.browser
import memory.memory
import workflows.custom_commands

logger = logging.getLogger("MAGNUS.HermesAgent")

class HermesAgent:
    """The central orchestrator implementing the Hermes Agent tool-calling loop, planning, and security."""
    
    def __init__(
        self,
        app_config: Optional[AppConfig] = None,
        model_router: Optional[ModelRouter] = None,
        tool_registry: Optional[ToolRegistry] = None,
        perm_manager: Optional[PermissionManager] = None
    ):
        self.config = app_config or config
        self.model_router = model_router or ModelRouter(self.config)
        self.tool_registry = tool_registry or registry
        self.permission_manager = perm_manager or permission_manager
        self.context = ConversationContext()
        self.planner = TaskPlanner()
        self.is_interrupted = threading.Event()
        self.event_callbacks: List[Callable[[Dict[str, Any]], None]] = []

    def register_event_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Register callback for UI / voice real-time notifications."""
        self.event_callbacks.append(callback)

    def _emit_event(self, event_type: str, data: Dict[str, Any]):
        event = {"type": event_type, "timestamp": time.time(), **data}
        for cb in self.event_callbacks:
            try:
                cb(event)
            except Exception as e:
                logger.error(f"Error in event callback: {e}")

    def interrupt(self):
        """Signal immediate cancellation of active execution/speech."""
        logger.info("Interrupt signal received. Halting active agent operations.")
        self.is_interrupted.set()
        self.planner.set_state(SystemState.IDLE, "Interrupted.")
        self._emit_event("interrupt", {"message": "Agent execution halted."})

    def _build_system_prompt(self) -> str:
        """Inject active memories and environment details into system prompt."""
        base_prompt = self.config.system_prompt
        
        # Inject memories
        memories = memory_storage.list_all()
        mem_str = ""
        if memories:
            mem_items = [f"- {k}: {v.get('value')}" for k, v in memories.items()]
            mem_str = "\n\nUser Stored Preferences & Facts:\n" + "\n".join(mem_items)

        security_rules = """
Security and Tool Calling Rules:
1. Always choose structured tools over guessing.
2. For screen questions ('what is on my screen'), call the 'analyze_screen' tool.
3. For opening applications, use 'open_application'.
4. For destructive operations (e.g. deleting files, formatting), the system will handle confirmation.
5. Provide crisp, professional, natural responses (avoid repetitive pleasantries).
"""
        return base_prompt + mem_str + security_rules

    def run_turn(self, user_input: str, images: Optional[List[str]] = None) -> Dict[str, Any]:
        """Execute a full conversational / tool execution turn."""
        self.is_interrupted.clear()
        clean_text = user_input.strip()
        logger.info(f"User Input: '{clean_text}'")
        self._emit_event("user_message", {"content": clean_text})

        # 1. Check for Stop / Interruption command
        if intent_router.check_stop_command(clean_text):
            self.interrupt()
            return {"status": "interrupted", "response": "Stopped."}

        # 2. Check if waiting for user confirmation
        if self.planner.current_state == SystemState.WAITING_FOR_CONFIRMATION and self.permission_manager.pending_confirmation:
            conf_decision = intent_router.check_confirmation_response(clean_text)
            if conf_decision is not None:
                pending = self.permission_manager.resolve_confirmation(conf_decision)
                if conf_decision:
                    self.planner.set_state(SystemState.EXECUTING, f"Executing confirmed action: {pending['tool_name']}")
                    tool_res = self.tool_registry.execute(pending["tool_name"], pending["arguments"])
                    self.context.add_tool_result(pending["tool_name"], tool_res.content)
                    self._emit_event("tool_executed", {"name": pending["tool_name"], "result": tool_res.content, "success": tool_res.success})
                    
                    # Continue reasoning after execution
                    return self._continue_agent_loop()
                else:
                    self.planner.set_state(SystemState.IDLE, "Action cancelled.")
                    resp = "Understood. The action was cancelled."
                    self.context.add_assistant_message(resp)
                    self._emit_event("assistant_message", {"content": resp})
                    return {"status": "cancelled", "response": resp}

        # 3. Check for custom workflow trigger
        wf = intent_router.match_custom_workflow(clean_text)
        if wf:
            self.planner.set_state(SystemState.EXECUTING, f"Executing workflow: {wf['name']}")
            self.context.add_user_message(clean_text)
            wf_res = self.tool_registry.execute("run_workflow", {"workflow_name": wf["name"]})
            resp = f"Workflow '{wf['name']}' executed successfully."
            self.context.add_assistant_message(resp)
            self.planner.set_state(SystemState.SPEAKING, resp)
            self._emit_event("assistant_message", {"content": resp, "workflow": wf["name"]})
            self.planner.set_state(SystemState.IDLE, "Ready.")
            return {"status": "success", "response": resp, "workflow": wf["name"]}

        # 4. Standard Agent Loop
        self.context.add_user_message(clean_text, images=images)
        self.planner.set_state(SystemState.THINKING, "Analyzing request...")
        return self._continue_agent_loop()

    def _continue_agent_loop(self, max_iterations: int = 8) -> Dict[str, Any]:
        """Iterate tool execution until final answer or confirmation requirement."""
        iteration = 0
        executed_tools = []

        while iteration < max_iterations:
            if self.is_interrupted.is_set():
                return {"status": "interrupted", "response": "Stopped."}

            iteration += 1
            system_prompt = self._build_system_prompt()
            tools_def = self.tool_registry.get_all_definitions()

            req = ModelRequest(
                messages=self.context.get_messages(),
                tools=tools_def,
                system_prompt=system_prompt,
                temperature=0.2,
                max_tokens=2048
            )

            try:
                response: ModelResponse = self.model_router.generate(req)
            except Exception as e:
                logger.error(f"Model generation error: {e}")
                err_resp = f"An error occurred while contacting AI model providers: {str(e)}"
                self.planner.set_state(SystemState.ERROR, err_resp)
                return {"status": "error", "response": err_resp}

            # If model returned no tool calls, this is the final response
            if not response.has_tool_calls():
                final_text = response.content or "Done."
                self.context.add_assistant_message(final_text)
                self.planner.set_state(SystemState.SPEAKING, final_text)
                self._emit_event("assistant_message", {
                    "content": final_text,
                    "provider": response.provider,
                    "model": response.model,
                    "latency_ms": response.latency_ms,
                    "tools_executed": executed_tools
                })
                self.planner.set_state(SystemState.IDLE, "Ready.")
                return {
                    "status": "success",
                    "response": final_text,
                    "provider": response.provider,
                    "model": response.model,
                    "tools_executed": executed_tools
                }

            # Handle tool calls
            self.context.add_assistant_message(response.content, tool_calls=response.tool_calls)

            for tc in response.tool_calls:
                if self.is_interrupted.is_set():
                    return {"status": "interrupted", "response": "Stopped."}

                perm = self.permission_manager.get_permission_level(tc.name, tc.arguments)
                
                # If tool requires confirmation
                if perm == PermissionLevel.CONFIRM:
                    conf = self.permission_manager.request_confirmation(tc.name, tc.arguments)
                    self.planner.set_state(SystemState.WAITING_FOR_CONFIRMATION, conf["prompt"])
                    self._emit_event("confirmation_required", conf)
                    return {
                        "status": "waiting_confirmation",
                        "response": conf["prompt"],
                        "pending_tool": tc.name,
                        "arguments": tc.arguments
                    }

                # If tool is restricted
                if perm == PermissionLevel.RESTRICTED:
                    err_msg = f"Tool '{tc.name}' is restricted by security policy."
                    self.context.add_tool_result(tc.name, err_msg, tool_call_id=tc.id)
                    continue

                # Execute SAFE tool
                self.planner.set_state(SystemState.EXECUTING, f"Executing: {tc.name}")
                self._emit_event("tool_executing", {"name": tc.name, "arguments": tc.arguments})
                tool_res = self.tool_registry.execute(tc.name, tc.arguments, tool_call_id=tc.id)
                executed_tools.append({"name": tc.name, "success": tool_res.success})
                self.context.add_tool_result(tc.name, tool_res.content, tool_call_id=tc.id)
                self._emit_event("tool_executed", {
                    "name": tc.name,
                    "result": tool_res.content,
                    "success": tool_res.success
                })

        # Max iteration fallback
        fallback_msg = "Task steps executed."
        self.planner.set_state(SystemState.IDLE, "Ready.")
        return {"status": "success", "response": fallback_msg, "tools_executed": executed_tools}

hermes_agent = HermesAgent()
