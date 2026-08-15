import unittest
from unittest.mock import MagicMock, patch
from models.base import ModelRequest, ChatMessage, ToolDefinition, ToolCall, ModelResponse
from models.gemini import GeminiProvider
from models.openrouter import OpenRouterProvider
from models.model_router import ModelRouter, SimulationProvider
from app.config import AppConfig

class TestModels(unittest.TestCase):
    
    def setUp(self):
        self.config = AppConfig(
            primary_provider="gemini",
            fallback_provider="openrouter",
            gemini_api_key="test_gemini_key",
            openrouter_api_key="test_openrouter_key"
        )
        self.router = ModelRouter(self.config)

    def test_gemini_message_conversion(self):
        provider = GeminiProvider(api_key="fake_key")
        messages = [
            ChatMessage(role="user", content="Hello Magnus"),
            ChatMessage(role="assistant", tool_calls=[ToolCall(name="take_screenshot", arguments={})]),
            ChatMessage(role="tool", name="take_screenshot", content='{"status": "success"}')
        ]
        gemini_contents = provider._convert_messages_to_gemini(messages)
        self.assertEqual(len(gemini_contents), 3)
        self.assertEqual(gemini_contents[0]["role"], "user")
        self.assertEqual(gemini_contents[1]["role"], "model")
        self.assertEqual(gemini_contents[2]["role"], "function")

    def test_openrouter_message_conversion(self):
        provider = OpenRouterProvider(api_key="fake_key")
        messages = [
            ChatMessage(role="user", content="Open Chrome"),
            ChatMessage(role="assistant", content="Opening Chrome.", tool_calls=[ToolCall(name="open_application", arguments={"app_name": "chrome"})])
        ]
        or_msgs = provider._convert_messages_to_openrouter(messages, system_prompt="Test System")
        self.assertEqual(len(or_msgs), 3) # system + user + assistant
        self.assertEqual(or_msgs[0]["role"], "system")
        self.assertEqual(or_msgs[1]["role"], "user")
        self.assertEqual(or_msgs[2]["role"], "assistant")

    def test_simulation_provider(self):
        sim = SimulationProvider()
        req = ModelRequest(messages=[ChatMessage(role="user", content="open chrome")])
        res = sim.generate(req)
        self.assertTrue(res.has_tool_calls())
        self.assertEqual(res.tool_calls[0].name, "open_application")
        self.assertEqual(res.tool_calls[0].arguments.get("app_name"), "chrome")

    @patch.object(GeminiProvider, "generate")
    @patch.object(OpenRouterProvider, "generate")
    def test_provider_fallback(self, mock_or, mock_gemini):
        # Primary Gemini raises error
        mock_gemini.side_effect = RuntimeError("Rate limited 429")
        
        # Fallback OpenRouter succeeds
        mock_or.return_value = ModelResponse(
            content="Fallback succeeded.",
            provider="openrouter",
            model="anthropic/claude-3.5-sonnet",
            latency_ms=120.0
        )

        req = ModelRequest(messages=[ChatMessage(role="user", content="What's the weather?")])
        res = self.router.generate(req)

        self.assertEqual(res.content, "Fallback succeeded.")
        self.assertEqual(res.provider, "openrouter")
        self.assertTrue(mock_gemini.called)
        self.assertTrue(mock_or.called)

    def test_telemetry_history(self):
        req = ModelRequest(messages=[ChatMessage(role="user", content="open notepad")])
        # Using simulation
        sim_router = ModelRouter(AppConfig(primary_provider="simulation"))
        sim_router.generate(req)
        
        telemetry = sim_router.get_recent_telemetry()
        self.assertGreater(len(telemetry), 0)
        self.assertIn("latency_ms", telemetry[-1])
        self.assertIn("provider", telemetry[-1])

if __name__ == "__main__":
    unittest.main()
