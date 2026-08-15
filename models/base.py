from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Union
from pydantic import BaseModel, Field
import time

class ToolCall(BaseModel):
    """Represents a structured tool invocation requested by the model."""
    id: str = Field(default_factory=lambda: f"call_{int(time.time()*1000)}")
    name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)

class ToolResult(BaseModel):
    """Represents the outcome of a tool execution."""
    tool_call_id: str
    name: str
    content: str
    success: bool = True
    error: Optional[str] = None
    data: Optional[Dict[str, Any]] = None

class ChatMessage(BaseModel):
    """Represents a single message in the conversation history."""
    role: str # "system", "user", "assistant", "tool"
    content: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None
    images: Optional[List[str]] = None # Base64 encoded images or image file paths

class ToolDefinition(BaseModel):
    """Defines a tool's interface for the LLM."""
    name: str
    description: str
    parameters: Dict[str, Any] = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {},
            "required": []
        }
    )

class ModelRequest(BaseModel):
    """Unified request passed to any ModelProvider."""
    messages: List[ChatMessage]
    tools: Optional[List[ToolDefinition]] = None
    system_prompt: Optional[str] = None
    temperature: float = 0.2
    max_tokens: int = 2048
    images: Optional[List[str]] = None

class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

class ModelResponse(BaseModel):
    """Unified response returned from any ModelProvider."""
    content: Optional[str] = None
    tool_calls: List[ToolCall] = Field(default_factory=list)
    provider: str
    model: str
    latency_ms: float = 0.0
    usage: TokenUsage = Field(default_factory=TokenUsage)
    finish_reason: Optional[str] = "stop"
    raw_response: Optional[Dict[str, Any]] = None

    def has_tool_calls(self) -> bool:
        return len(self.tool_calls) > 0

class ModelProvider(ABC):
    """Abstract interface for AI model providers."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider identifier (e.g. 'gemini', 'openrouter')."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if provider is configured and ready."""
        pass

    @abstractmethod
    def generate(self, request: ModelRequest) -> ModelResponse:
        """Generate response synchronously."""
        pass

    async def generate_async(self, request: ModelRequest) -> ModelResponse:
        """Default async wrapper running in thread executor."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.generate, request)
