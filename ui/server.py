import os
import json
import time
import asyncio
import threading
import logging
from pathlib import Path
from typing import Set, Dict, Any
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.parse
from app.config import config, load_config
from agent.hermes_agent import hermes_agent
from agent.planner import SystemState
from permissions.manager import permission_manager
from memory.storage import memory_storage
from workflows.custom_commands import workflow_manager
from voice.text_to_speech import tts_engine

logger = logging.getLogger("MAGNUS.Server")

STATIC_DIR = Path(__file__).parent / "static"

class MagnusHTTPHandler(SimpleHTTPRequestHandler):
    """Handles static web UI assets and REST API endpoints."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_get(parsed.path)
        else:
            # Serve index.html or static files
            if parsed.path == "/":
                self.path = "/index.html"
            super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8") if content_length > 0 else "{}"
        
        try:
            data = json.loads(body) if body else {}
        except Exception:
            data = {}

        self._handle_api_post(parsed.path, data)

    def _send_json(self, data: Dict[str, Any], status_code: int = 200):
        response_bytes = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
        self.wfile.write(response_bytes)

    def _handle_api_get(self, path: str):
        if path == "/api/status":
            summary = config.get_sanitized_summary()
            summary["state"] = hermes_agent.planner.current_state.value
            summary["pending_confirmation"] = permission_manager.pending_confirmation
            self._send_json(summary)
        elif path == "/api/telemetry":
            self._send_json({"telemetry": hermes_agent.model_router.get_recent_telemetry()})
        elif path == "/api/memories":
            self._send_json({"memories": memory_storage.list_all()})
        elif path == "/api/workflows":
            self._send_json({"workflows": workflow_manager.list_all()})
        else:
            self._send_json({"error": "Not found"}, 404)

    def _handle_api_post(self, path: str, data: Dict[str, Any]):
        if path == "/api/chat":
            user_text = data.get("text", "")
            images = data.get("images")
            
            # Run turn in agent
            result = hermes_agent.run_turn(user_text, images=images)
            
            # Speak result if voice is enabled and response is present
            if config.voice_enabled and result.get("response") and result.get("status") != "interrupted":
                tts_engine.speak(result["response"])

            self._send_json(result)

        elif path == "/api/confirm":
            approved = data.get("approved", False)
            pending = permission_manager.resolve_confirmation(approved)
            if pending:
                if approved:
                    tool_res = hermes_agent.tool_registry.execute(pending["tool_name"], pending["arguments"])
                    hermes_agent.context.add_tool_result(pending["tool_name"], tool_res.content)
                    res = hermes_agent._continue_agent_loop()
                else:
                    resp = "Understood. The action was cancelled."
                    hermes_agent.context.add_assistant_message(resp)
                    res = {"status": "cancelled", "response": resp}
                self._send_json(res)
            else:
                self._send_json({"status": "no_pending_confirmation"})

        elif path == "/api/interrupt":
            hermes_agent.interrupt()
            tts_engine.stop()
            self._send_json({"status": "interrupted"})

        elif path == "/api/config":
            # Update settings dynamically
            for k, v in data.items():
                if hasattr(config, k):
                    setattr(config, k, v)
                    os.environ[k.upper()] = str(v)
            # Reinitialize providers
            hermes_agent.model_router._initialize_providers()
            self._send_json({"status": "updated", "config": config.get_sanitized_summary()})

        elif path == "/api/memories/delete":
            key = data.get("key")
            deleted = memory_storage.delete(key)
            self._send_json({"status": "success" if deleted else "not_found"})

        elif path == "/api/memories/clear":
            memory_storage.clear()
            self._send_json({"status": "success"})

        else:
            self._send_json({"error": "Unknown endpoint"}, 404)

class MagnusServer:
    """Manages the UI HTTP server."""
    def __init__(self, host: str = "127.0.0.1", port: int = 8765):
        self.host = host
        self.port = port
        self.http_server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        try:
            self.http_server = HTTPServer((self.host, self.port), MagnusHTTPHandler)
            self._thread = threading.Thread(target=self.http_server.serve_forever, daemon=True)
            self._thread.start()
            logger.info(f"MAGNUS UI Server active at http://{self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to start UI Server on {self.host}:{self.port}: {e}")

    def stop(self):
        if self.http_server:
            self.http_server.shutdown()
            self.http_server.server_close()
            logger.info("MAGNUS UI Server stopped.")

ui_server = MagnusServer(host=config.server_host, port=config.server_port)
