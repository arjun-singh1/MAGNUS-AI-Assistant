# MAGNUS — Intelligent Voice Computer Assistant

MAGNUS is a Python-based Windows desktop assistant combining voice interaction, language model routing, conversation memory and task automation. It uses a Hermes agent orchestration layer with Gemini and OpenRouter providers. The project explores multi-step tool execution and permission checks for desktop operations.

---

## Features

- **Voice-First Interaction**: Configurable wake word (`"Magnus"`), push-to-talk (`Space` or UI button), and instant interruption (`"Stop"`, `"Cancel"`, `"Never mind"`).
- **Hermes Agent Runtime**: Multi-step task planning, dynamic tool selection, context memory, and structured reasoning loops.
- **Dual AI Provider Architecture**: Switching and automated failover between **Google Gemini API** (`gemini-2.0-flash`, `gemini-1.5-pro`) and **OpenRouter API** (`claude-3.5-sonnet`, `gemini-2.0`, etc.) with telemetry logging.
- **Computer Control**: Native Windows API control for mouse movement, clicks, scrolling, keyboard typing, and global hotkeys (`Ctrl+C`, `Alt+Tab`, `Win+R`, etc.).
- **Screen Understanding**: Real-time screenshot capture and multimodal vision analysis answering natural queries like *"Magnus, what's currently on my screen?"*.
- **Filesystem & Application Management**: Discovery and launching of desktop apps (`Chrome`, `VS Code`, `Spotify`, `Notepad`, `Terminal`), file search by date/name, reading, writing, and organizing.
- **Human-in-the-Loop Security**: Three-tiered permissions (`SAFE`, `CONFIRM`, `RESTRICTED`), dangerous terminal command interceptor, file deletion guardrails, and prompt-injection defense.
- **Persistent Memory**: Transparent, editable, and deletable storage for user preferences, coding projects, and macros.
- **Custom Workflows**: Define and execute multi-step macros like *"Prepare my workspace"*.
- **Desktop Interface**: Dark interface with dynamic sound wave visualizer, live transcript feed, task progression tracker, and settings panel.

---

## Architecture Overview

```
                                  +-------------------+
                                  | Microphone / PTT  |
                                  +---------+---------+
                                            |
                                            v
                                 +---------------------+
                                 | Wake Word Detector  | (Keyword: "Magnus")
                                 +----------+----------+
                                            |
                                            v
                                 +---------------------+
                                 |   Speech-to-Text    | (Web Speech / Windows Audio)
                                 +----------+----------+
                                            |
                                            v
+-----------------------------------------------------------------------------------+
|                            HERMES AGENT ORCHESTRATOR                              |
|                                                                                   |
|  +--------------------+    +--------------------+    +-------------------------+  |
|  | Context Manager    |--->| Intent Router      |--->| Task Planner & State    |  |
|  +--------------------+    +--------------------+    +-------------------------+  |
|                                     |                                             |
|                                     v                                             |
|                        +--------------------------+                               |
|                        |       Model Router       |                               |
|                        +-------------+------------+                               |
|                                      |                                            |
|                 +--------------------+--------------------+                       |
|                 |                                         |                       |
|                 v                                         v                       |
|      +---------------------+                   +--------------------+             |
|      |   Gemini Provider   | <--(Failover)-->  | OpenRouter Provider|             |
|      +---------------------+                   +--------------------+             |
+-----------------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------------+
|                        CENTRAL TOOL REGISTRY & PERMISSIONS                        |
|                                                                                   |
|  [SAFE] Automatically Executed         [CONFIRM] Requires User Confirmation       |
|  - mouse_move / mouse_click             - delete_file / clear_memories             |
|  - keyboard_type / keyboard_hotkey      - dangerous shell commands                 |
|  - open_application / focus_app         - bulk file moves / modifications          |
|  - take_screenshot / analyze_screen                                               |
|  - search_web / read_webpage                                                      |
+-----------------------------------------------------------------------------------+
                                      |
                                      v
                               +--------------+
                               |     TTS      | (Windows SAPI5 / Web Speech)
                               +------+-------+
                                      |
                                      v
                               +--------------+
                               |   Speaker    |
                               +--------------+
```

---

## Project Structure

```
MAGNUS/
├── app/
│   ├── config.py             # Central Pydantic configuration & env loader
│   ├── lifecycle.py          # Pre-flight checks, logger & key masking
│   └── main.py               # Coordinator for Voice, UI Server & CLI
│
├── agent/
│   ├── hermes_agent.py       # Core Hermes tool-calling loop & orchestrator
│   ├── planner.py            # State transitions & multi-step execution tracker
│   ├── router.py             # Fast intent matcher (Stop, Confirmations, Macros)
│   └── context.py            # Conversation history & sliding token window
│
├── models/
│   ├── base.py               # Standard ModelProvider & ChatMessage interfaces
│   ├── gemini.py             # Google Gemini REST client with multimodal tools
│   ├── openrouter.py         # OpenRouter OpenAI-compatible client
│   └── model_router.py       # Resilient provider router with auto-fallback
│
├── tools/
│   ├── registry.py           # Tool decorator, metadata & execution wrapper
│   ├── computer/
│   │   ├── mouse.py          # Pixel-accurate native mouse operations
│   │   ├── keyboard.py       # Typing, single keys, and hotkey combinations
│   │   └── screen.py         # Screenshot capture & screen vision analysis
│   ├── system/
│   │   └── applications.py   # Windows app discovery, focus, & process control
│   ├── filesystem/
│   │   └── files.py          # Search, read, write, copy, move, delete
│   ├── terminal/
│   │   └── terminal.py       # PowerShell subprocess runner
│   └── browser/
│       └── browser.py        # Web search, URL opening, webpage text reader
│
├── permissions/
│   └── manager.py            # Tool permission levels (SAFE/CONFIRM/RESTRICTED)
│
├── memory/
│   ├── storage.py            # Persistent JSON memory store
│   └── memory.py             # User preferences & fact recall tools
│
├── workflows/
│   └── custom_commands.py    # Custom multi-step command sequences
│
├── voice/
│   ├── audio.py              # Audio device & playback interrupt flag
│   ├── wakeword.py           # Background wake word listener
│   ├── speech_to_text.py     # Speech recognition abstraction
│   └── text_to_speech.py     # Native SAPI5 & Web Speech synthesis
│
├── ui/
│   ├── server.py             # REST API & static file web server
│   └── static/
│       ├── index.html        # Futuristic Cyber HUD web interface
│       ├── style.css         # Dark glassmorphism & neon glowing styling
│       └── app.js            # Web Speech API, waveform visualizer & sync
│
├── tests/                    # Comprehensive unit & integration tests
│   ├── test_models.py
│   ├── test_tools.py
│   ├── test_agent.py
│   ├── test_security.py
│   ├── test_memory.py
│   └── test_workflows.py
│
├── .env.example              # Environment variables template
├── requirements.txt          # Python dependencies
├── run.py                    # Root entrypoint
└── README.md
```

---

## Quick Start

### 1. Prerequisites
- **Python 3.10+** (Tested on Python 3.10 - 3.14 on Windows)
- Windows 10 or 11

### 2. Clone & Install Dependencies
```bash
git clone https://github.com/arjun-singh1/MAGNUS-AI-Assistant.git
cd MAGNUS-AI-Assistant

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
copy .env.example .env
```

Edit `.env` and add your API keys:
```env
PRIMARY_PROVIDER=gemini
FALLBACK_PROVIDER=openrouter

# Google Gemini API Key (Get at https://aistudio.google.com/)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.0-flash

# OpenRouter API Key (Get at https://openrouter.ai/keys)
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=anthropic/claude-3.5-sonnet

# Voice Settings
WAKE_WORD=magnus
VOICE_ENABLED=true
```

*(Note: If you run MAGNUS without API keys, it automatically runs in offline Simulation Mode for local testing and demonstration).*

---

## Running MAGNUS

### Launch Full Desktop Interface (Web HUD)
```bash
python run.py
```
This automatically starts the local server at `http://127.0.0.1:8765` and opens your browser.

### Launch Interactive CLI Mode
```bash
python run.py --cli
```

### Run Diagnostics & Unit Tests
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## Natural Language Command Examples

| Voice Command | Action Taken |
| :--- | :--- |
| **"Magnus, open Chrome."** | Launches Google Chrome |
| **"Magnus, open VS Code."** | Launches Visual Studio Code |
| **"Magnus, search the web for NVIDIA latest news."** | Conducts web search and summarizes findings |
| **"Magnus, take a screenshot."** | Captures desktop and saves PNG |
| **"Magnus, what is currently on my screen?"** | Takes screenshot and analyzes active windows via Vision LLM |
| **"Magnus, create a folder called Projects on my desktop."** | Creates `Desktop/Projects` directory |
| **"Magnus, what applications are open?"** | Lists running desktop apps |
| **"Magnus, type 'console.log(\"Hello\");' into Notepad."** | Focuses window and types text |
| **"Magnus, prepare my workspace."** | Executes multi-step macro (VS Code + Terminal + Chrome) |
| **"Magnus, remember that my project is called Market Engine."** | Stores fact persistently in memory |
| **"Magnus, delete this file."** | Evaluates safety & prompts for human confirmation |
| **"Magnus, stop."** | Instantly halts active speech and operations |

---

## Model Routing and Reliability Benchmark

Run the offline router benchmark without API keys or desktop actions:

```bash
python benchmark_router.py --repeats 10
```

The benchmark evaluates five predefined intents repeated ten times. It reports response rate, exact tool-selection accuracy, median and p95 router latency, fallback rate and simulation versus live-provider response rates. Detailed results are written to `reports/router_benchmark.json`.

The Windows CI workflow runs model unit tests and publishes the benchmark report as an Actions artifact. Simulation is a deterministic smoke test, not evidence of general LLM accuracy, live provider latency, fallback resilience or desktop task completion. No desktop tools are executed during benchmarking. Live benchmarking is optional and may incur API charges.

[Validation runs](https://github.com/arjun-singh1/MAGNUS-AI-Assistant/actions)

## Security & Permissions

MAGNUS includes the following permission and input-handling mechanisms. These do not guarantee security:
1. **No Raw Arbitrary Code Execution**: The LLM interacts strictly through typed, structured tools with validated parameter schemas.
2. **Permission Levels**:
   - `SAFE`: Non-destructive queries (app launching, web searches, screenshots).
   - `CONFIRM`: Destructive actions (file deletion, dangerous shell commands like `rmdir`, `format`, `del /s`, `reg delete`, `shutdown`) pause and ask the user for confirmation.
   - `RESTRICTED`: High-risk actions blocked unless explicitly allowed.
3. **Indirect Prompt Injection Defense**: Untrusted text from scraped webpages or files is isolated inside `<UNTRUSTED_CONTENT>` containers to distinguish external content from user instructions; this does not eliminate prompt-injection risk.
4. **Key Masking**: API keys and tokens are designed to be masked in logs.

---

## Adding a New Tool

Registering a new capability in MAGNUS is as simple as adding a decorated function:

```python
from tools.registry import registry
from permissions.manager import PermissionLevel

@registry.register(
    name="get_current_weather",
    description="Retrieve weather information for a given city.",
    parameters={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name, e.g. 'Tokyo'"}
        },
        "required": ["city"]
    },
    permission_level=PermissionLevel.SAFE
)
def get_current_weather(city: str):
    # Tool logic here
    return {"status": "success", "city": city, "temperature": "22°C"}
```

---

## License
MIT License (as documented by the project).
