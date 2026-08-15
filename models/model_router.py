import time
import logging
from typing import Dict, Any, Optional, List
from models.base import ModelProvider, ModelRequest, ModelResponse, ToolCall, TokenUsage, ChatMessage
from models.gemini import GeminiProvider
from models.openrouter import OpenRouterProvider
from app.config import AppConfig

logger = logging.getLogger("MAGNUS.ModelRouter")

class SimulationProvider(ModelProvider):
    """Fallback simulation provider used when no external API keys are configured or in offline tests."""
    
    @property
    def name(self) -> str:
        return "simulation"

    def is_available(self) -> bool:
        return True

    def generate(self, request: ModelRequest) -> ModelResponse:
        # Check if the last message was a tool result
        if request.messages and request.messages[-1].role in ("tool", "function"):
            last_tool = request.messages[-1].name or "action"
            return ModelResponse(
                content=f"Task complete. {last_tool.replace('_', ' ').capitalize()} executed successfully.",
                tool_calls=[],
                provider=self.name,
                model="simulation-engine",
                latency_ms=5.0,
                usage=TokenUsage(prompt_tokens=15, completion_tokens=10, total_tokens=25),
                finish_reason="stop"
            )

        # Determine intent from the last user message
        last_user_msg = ""
        for m in reversed(request.messages):
            if m.role == "user" and m.content:
                last_user_msg = m.content.lower()
                break

        tool_calls: List[ToolCall] = []
        content = "Understood."

        # Intelligent basic rule matching for simulation / offline demo
        if "open chrome" in last_user_msg or "launch chrome" in last_user_msg:
            tool_calls.append(ToolCall(name="open_application", arguments={"app_name": "chrome"}))
            content = "Opening Chrome."
        elif "open vs code" in last_user_msg or "open visual studio code" in last_user_msg or "open vscode" in last_user_msg:
            tool_calls.append(ToolCall(name="open_application", arguments={"app_name": "code"}))
            content = "Opening Visual Studio Code."
        elif "open notepad" in last_user_msg:
            tool_calls.append(ToolCall(name="open_application", arguments={"app_name": "notepad"}))
            content = "Opening Notepad."
        elif "type" in last_user_msg and "notepad" in last_user_msg:
            text_to_type = last_user_msg.split("type")[-1].replace("into notepad", "").strip(" :\"'")
            if not text_to_type:
                text_to_type = "Hello from MAGNUS!"
            tool_calls.append(ToolCall(name="keyboard_type", arguments={"text": text_to_type}))
            content = f"Typing '{text_to_type}' into the active window."
        elif "screenshot" in last_user_msg:
            tool_calls.append(ToolCall(name="take_screenshot", arguments={}))
            content = "I've taken a screenshot."
        elif "what" in last_user_msg and ("screen" in last_user_msg or "open" in last_user_msg):
            tool_calls.append(ToolCall(name="analyze_screen", arguments={"prompt": "Describe the main open windows and content visible on the screen."}))
            content = "Analyzing the current screen."
        elif "search" in last_user_msg:
            query = last_user_msg.split("search")[-1].replace("the web for", "").replace("for", "").strip()
            tool_calls.append(ToolCall(name="search_web", arguments={"query": query}))
            content = f"Searching for {query}."
        elif "create a folder" in last_user_msg or "create folder" in last_user_msg:
            folder_name = last_user_msg.split("called")[-1].split("named")[-1].strip(" :\"'")
            tool_calls.append(ToolCall(name="create_directory", arguments={"directory_path": folder_name}))
            content = f"Creating directory '{folder_name}'."
        elif "list files" in last_user_msg or "find file" in last_user_msg:
            tool_calls.append(ToolCall(name="list_files", arguments={"directory_path": "."}))
            content = "Listing files in the current workspace."
        elif "running" in last_user_msg or "what's open" in last_user_msg:
            tool_calls.append(ToolCall(name="list_running_applications", arguments={}))
            content = "Checking running applications."
        else:
            content = f"I received your request: '{last_user_msg}'. Ready to execute."

        return ModelResponse(
            content=content,
            tool_calls=tool_calls,
            provider=self.name,
            model="simulation-engine",
            latency_ms=10.0,
            usage=TokenUsage(prompt_tokens=10, completion_tokens=15, total_tokens=25),
            finish_reason="stop"
        )


class ModelRouter:
    """Intelligent router that dispatches requests to primary provider with automatic fallback."""
    
    def __init__(self, config: AppConfig):
        self.config = config
        self.providers: Dict[str, ModelProvider] = {}
        self.telemetry_history: List[Dict[str, Any]] = []
        self._initialize_providers()

    def _initialize_providers(self):
        """Instantiate configured providers."""
        # Gemini Provider
        self.providers["gemini"] = GeminiProvider(
            api_key=self.config.gemini_api_key,
            model=self.config.gemini_model,
            temperature=self.config.gemini_temperature
        )

        # OpenRouter Provider
        self.providers["openrouter"] = OpenRouterProvider(
            api_key=self.config.openrouter_api_key,
            model=self.config.openrouter_model,
            temperature=self.config.openrouter_temperature
        )

        # Local simulation fallback
        self.providers["simulation"] = SimulationProvider()

    def get_provider(self, name: str) -> Optional[ModelProvider]:
        return self.providers.get(name.lower())

    def generate(self, request: ModelRequest) -> ModelResponse:
        """Route request to primary provider with automatic fallback and telemetry logging."""
        primary_name = self.config.primary_provider.lower()
        fallback_name = self.config.fallback_provider.lower()

        primary_provider = self.get_provider(primary_name)
        fallback_provider = self.get_provider(fallback_name)

        # Step 1: Attempt Primary Provider if available
        if primary_provider and primary_provider.is_available():
            try:
                logger.debug(f"Routing request to primary provider: {primary_name} ({getattr(primary_provider, 'model', 'default')})")
                response = primary_provider.generate(request)
                self._record_telemetry(
                    provider=response.provider,
                    model=response.model,
                    latency_ms=response.latency_ms,
                    success=True,
                    tool_calls=[tc.name for tc in response.tool_calls],
                    error=None
                )
                return response
            except Exception as e:
                logger.warning(f"Primary provider '{primary_name}' failed: {e}. Attempting fallback to '{fallback_name}'...")
                self._record_telemetry(
                    provider=primary_name,
                    model=getattr(primary_provider, 'model', 'unknown'),
                    latency_ms=0,
                    success=False,
                    tool_calls=[],
                    error=str(e)
                )

        # Step 2: Attempt Fallback Provider if available
        if fallback_provider and fallback_provider.is_available():
            try:
                logger.info(f"Using fallback provider: {fallback_name}")
                response = fallback_provider.generate(request)
                self._record_telemetry(
                    provider=response.provider,
                    model=response.model,
                    latency_ms=response.latency_ms,
                    success=True,
                    tool_calls=[tc.name for tc in response.tool_calls],
                    error=None,
                    is_fallback=True
                )
                return response
            except Exception as e:
                logger.error(f"Fallback provider '{fallback_name}' also failed: {e}")
                self._record_telemetry(
                    provider=fallback_name,
                    model=getattr(fallback_provider, 'model', 'unknown'),
                    latency_ms=0,
                    success=False,
                    tool_calls=[],
                    error=str(e),
                    is_fallback=True
                )

        # Step 3: Use Simulation Provider as last resort
        logger.info("Using Simulation provider (offline mode)")
        sim_provider = self.providers["simulation"]
        response = sim_provider.generate(request)
        self._record_telemetry(
            provider="simulation",
            model="simulation-engine",
            latency_ms=response.latency_ms,
            success=True,
            tool_calls=[tc.name for tc in response.tool_calls],
            error="No configured live provider available"
        )
        return response

    async def generate_async(self, request: ModelRequest) -> ModelResponse:
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.generate, request)

    def _record_telemetry(self, provider: str, model: str, latency_ms: float, success: bool, tool_calls: list, error: Optional[str], is_fallback: bool = False):
        """Append sanitized telemetry event."""
        entry = {
            "timestamp": time.time(),
            "provider": provider,
            "model": model,
            "latency_ms": round(latency_ms, 2),
            "success": success,
            "tool_calls": tool_calls,
            "error": error,
            "is_fallback": is_fallback
        }
        self.telemetry_history.append(entry)
        if len(self.telemetry_history) > 100:
            self.telemetry_history.pop(0)

    def get_recent_telemetry(self, limit: int = 10) -> List[Dict[str, Any]]:
        return self.telemetry_history[-limit:]
