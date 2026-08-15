import time
import json
import base64
import logging
from typing import Optional, Dict, Any, List
import requests
from models.base import ModelProvider, ModelRequest, ModelResponse, ToolCall, TokenUsage, ChatMessage

logger = logging.getLogger("MAGNUS.Gemini")

class GeminiProvider(ModelProvider):
    """Direct Google Gemini REST API provider with function calling and multimodal vision."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash", temperature: float = 0.2):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    @property
    def name(self) -> str:
        return "gemini"

    def is_available(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def _convert_messages_to_gemini(self, messages: List[ChatMessage]) -> List[Dict[str, Any]]:
        """Convert standard ChatMessage format to Gemini contents schema."""
        gemini_contents = []

        for msg in messages:
            parts = []

            # Handle text content
            if msg.content:
                parts.append({"text": msg.content})

            # Handle base64 / inline images
            if msg.images:
                for img in msg.images:
                    # Clean prefix if present
                    raw_b64 = img
                    mime_type = "image/png"
                    if "data:" in raw_b64 and ";base64," in raw_b64:
                        mime_part, b64_part = raw_b64.split(";base64,")
                        mime_type = mime_part.replace("data:", "")
                        raw_b64 = b64_part
                    
                    parts.append({
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": raw_b64
                        }
                    })

            # Handle assistant tool calls
            if msg.role in ("assistant", "model") and msg.tool_calls:
                for tc in msg.tool_calls:
                    parts.append({
                        "functionCall": {
                            "name": tc.name,
                            "args": tc.arguments
                        }
                    })
                gemini_contents.append({
                    "role": "model",
                    "parts": parts
                })
                continue

            # Handle tool response
            if msg.role in ("tool", "function"):
                gemini_contents.append({
                    "role": "function",
                    "parts": [{
                        "functionResponse": {
                            "name": msg.name or "tool_result",
                            "response": {
                                "name": msg.name or "tool_result",
                                "content": msg.content or "{}"
                            }
                        }
                    }]
                })
                continue

            # Map standard roles
            role = "user" if msg.role == "user" else "model"
            if parts:
                gemini_contents.append({
                    "role": role,
                    "parts": parts
                })

        return gemini_contents

    def _convert_tools_to_gemini(self, tools: list) -> List[Dict[str, Any]]:
        """Convert ToolDefinition to Gemini functionDeclarations."""
        declarations = []
        for t in tools:
            # Clean JSON schema for Gemini compatibility
            params = dict(t.parameters) if hasattr(t, "parameters") else dict(t.get("parameters", {}))
            declarations.append({
                "name": t.name if hasattr(t, "name") else t.get("name"),
                "description": t.description if hasattr(t, "description") else t.get("description", ""),
                "parameters": params
            })
        return [{"functionDeclarations": declarations}]

    def generate(self, request: ModelRequest) -> ModelResponse:
        if not self.is_available():
            raise ValueError("Gemini API key is not configured.")

        url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
        
        payload: Dict[str, Any] = {
            "contents": self._convert_messages_to_gemini(request.messages),
            "generationConfig": {
                "temperature": request.temperature if request.temperature is not None else self.temperature,
                "maxOutputTokens": request.max_tokens,
            }
        }

        # System instruction
        if request.system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": request.system_prompt}]
            }

        # Tools
        if request.tools:
            payload["tools"] = self._convert_tools_to_gemini(request.tools)

        start_time = time.time()
        try:
            response = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=45
            )
        except requests.exceptions.Timeout:
            raise TimeoutError(f"Gemini API request timed out after 45s (Model: {self.model})")
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Gemini API network error: {e}")

        latency_ms = (time.time() - start_time) * 1000

        if response.status_code != 200:
            err_msg = response.text
            try:
                err_json = response.json()
                err_msg = err_json.get("error", {}).get("message", response.text)
            except Exception:
                pass
            raise RuntimeError(f"Gemini API Error ({response.status_code}): {err_msg}")

        data = response.json()
        
        # Parse output
        content_text = ""
        tool_calls: List[ToolCall] = []

        candidates = data.get("candidates", [])
        finish_reason = "stop"
        if candidates:
            first_candidate = candidates[0]
            finish_reason = first_candidate.get("finishReason", "stop")
            content_obj = first_candidate.get("content", {})
            parts = content_obj.get("parts", [])
            for part in parts:
                if "text" in part:
                    content_text += part["text"]
                if "functionCall" in part:
                    fc = part["functionCall"]
                    tool_calls.append(ToolCall(
                        id=f"call_{int(time.time()*1000)}_{len(tool_calls)}",
                        name=fc.get("name", ""),
                        arguments=fc.get("args", {})
                    ))

        # Parse usage
        usage_meta = data.get("usageMetadata", {})
        usage = TokenUsage(
            prompt_tokens=usage_meta.get("promptTokenCount", 0),
            completion_tokens=usage_meta.get("candidatesTokenCount", 0),
            total_tokens=usage_meta.get("totalTokenCount", 0)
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
