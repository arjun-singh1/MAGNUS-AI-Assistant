import time
import json
import logging
from typing import Optional, Dict, Any, List
import requests
from models.base import ModelProvider, ModelRequest, ModelResponse, ToolCall, TokenUsage, ChatMessage

logger = logging.getLogger("MAGNUS.OpenRouter")

class OpenRouterProvider(ModelProvider):
    """OpenRouter API provider supporting standard chat completions, vision, and tool calling."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "anthropic/claude-3.5-sonnet", temperature: float = 0.2):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    @property
    def name(self) -> str:
        return "openrouter"

    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def _convert_messages_to_openrouter(self, messages: List[ChatMessage], system_prompt: Optional[str]) -> List[Dict[str, Any]]:
        """Convert ChatMessage list to OpenAI-style messages."""
        formatted_messages = []

        if system_prompt:
            formatted_messages.append({
                "role": "system",
                "content": system_prompt
            })

        for msg in messages:
            # Handle tool call responses
            if msg.role in ("tool", "function"):
                formatted_messages.append({
                    "role": "tool",
                    "tool_call_id": msg.tool_call_id or "call_0",
                    "name": msg.name,
                    "content": msg.content or "{}"
                })
                continue

            # Handle assistant messages with tool calls
            if msg.role == "assistant" and msg.tool_calls:
                formatted_calls = []
                for tc in msg.tool_calls:
                    formatted_calls.append({
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.name,
                            "arguments": json.dumps(tc.arguments) if isinstance(tc.arguments, dict) else str(tc.arguments)
                        }
                    })
                formatted_messages.append({
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": formatted_calls
                })
                continue

            # Handle multimodal user messages
            if msg.images and len(msg.images) > 0:
                content_parts = []
                if msg.content:
                    content_parts.append({"type": "text", "text": msg.content})
                for img in msg.images:
                    url_val = img if img.startswith("data:") else f"data:image/png;base64,{img}"
                    content_parts.append({
                        "type": "image_url",
                        "image_url": {"url": url_val}
                    })
                formatted_messages.append({
                    "role": msg.role,
                    "content": content_parts
                })
            else:
                formatted_messages.append({
                    "role": msg.role,
                    "content": msg.content or ""
                })

        return formatted_messages

    def _convert_tools_to_openrouter(self, tools: list) -> List[Dict[str, Any]]:
        """Convert ToolDefinition list to OpenAI tools format."""
        formatted = []
        for t in tools:
            name = t.name if hasattr(t, "name") else t.get("name")
            desc = t.description if hasattr(t, "description") else t.get("description", "")
            params = t.parameters if hasattr(t, "parameters") else t.get("parameters", {})
            formatted.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc,
                    "parameters": params
                }
            })
        return formatted

    def generate(self, request: ModelRequest) -> ModelResponse:
        if not self.is_available():
            raise ValueError("OpenRouter API key is not configured.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/magnus-assistant",
            "X-Title": "MAGNUS Voice Assistant"
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": self._convert_messages_to_openrouter(request.messages, request.system_prompt),
            "temperature": request.temperature if request.temperature is not None else self.temperature,
            "max_tokens": request.max_tokens
        }

        if request.tools:
            payload["tools"] = self._convert_tools_to_openrouter(request.tools)
            payload["tool_choice"] = "auto"

        start_time = time.time()
        try:
            response = requests.post(
                self.base_url,
                headers=headers,
                json=payload,
                timeout=45
            )
        except requests.exceptions.Timeout:
            raise TimeoutError(f"OpenRouter API request timed out after 45s (Model: {self.model})")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"OpenRouter network error: {e}")

        latency_ms = (time.time() - start_time) * 1000

        if response.status_code != 200:
            err_msg = response.text
            try:
                err_json = response.json()
                err_msg = err_json.get("error", {}).get("message", response.text)
            except Exception:
                pass
            raise RuntimeError(f"OpenRouter API Error ({response.status_code}): {err_msg}")

        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError("OpenRouter returned empty choices list.")

        choice = choices[0]
        msg = choice.get("message", {})
        content_text = msg.get("content")
        finish_reason = choice.get("finish_reason", "stop")

        tool_calls: List[ToolCall] = []
        if "tool_calls" in msg and msg["tool_calls"]:
            for tc in msg["tool_calls"]:
                func = tc.get("function", {})
                raw_args = func.get("arguments", "{}")
                if isinstance(raw_args, str):
                    try:
                        args = json.loads(raw_args)
                    except Exception:
                        args = {"raw_arguments": raw_args}
                else:
                    args = raw_args or {}
                
                tool_calls.append(ToolCall(
                    id=tc.get("id", f"call_{int(time.time()*1000)}"),
                    name=func.get("name", ""),
                    arguments=args
                ))

        usage_obj = data.get("usage", {})
        usage = TokenUsage(
            prompt_tokens=usage_obj.get("prompt_tokens", 0),
            completion_tokens=usage_obj.get("completion_tokens", 0),
            total_tokens=usage_obj.get("total_tokens", 0)
        )

        return ModelResponse(
            content=content_text.strip() if content_text else None,
            tool_calls=tool_calls,
            provider=self.name,
            model=self.model,
            latency_ms=latency_ms,
            usage=usage,
            finish_reason=finish_reason,
            raw_response=data
        )
