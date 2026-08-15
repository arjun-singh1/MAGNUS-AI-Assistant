import os
import sys
import time
import subprocess
import logging
from app.config import config
from app.lifecycle import lifecycle
from agent.hermes_agent import hermes_agent
from voice.wakeword import wakeword_detector
from voice.text_to_speech import tts_engine
from ui.server import ui_server

logger = logging.getLogger("MAGNUS.Main")

def on_wake_word_command(command: str):
    """Callback when wake word is triggered locally via audio mic."""
    logger.info(f"Wake word callback triggered with command: '{command}'")
    if not command:
        tts_engine.speak("How can I help you?")
        return

    result = hermes_agent.run_turn(command)
    if result.get("response") and result.get("status") != "interrupted":
        tts_engine.speak(result["response"])

def open_ui_in_browser(ui_url: str):
    """Forcibly and instantly launch the browser window to the MAGNUS UI."""
    try:
        if sys.platform == "win32":
            # Native Windows ShellExecute for instant browser popup
            os.system(f"start {ui_url}")
        else:
            import webbrowser
            webbrowser.open(ui_url)
    except Exception as e:
        logger.warning(f"Could not automatically launch browser: {e}")

def run_cli_loop():
    """Interactive command-line mode for MAGNUS."""
    print("\n" + "=" * 65)
    print(f" MAGNUS CLI — Intelligent Voice Assistant ({config.primary_provider.upper()})")
    print(" Type 'exit' or 'quit' to close. Type 'stop' to interrupt.")
    print("=" * 65 + "\n")

    while True:
        try:
            user_input = input("You > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "bye"):
                print("MAGNUS > Goodbye.")
                break

            result = hermes_agent.run_turn(user_input)
            resp = result.get("response", "Done.")
            print(f"MAGNUS > {resp}")

            if config.voice_enabled and result.get("status") != "interrupted":
                tts_engine.speak(resp)

        except (KeyboardInterrupt, EOFError):
            print("\nMAGNUS > Exiting...")
            break
        except Exception as e:
            print(f"MAGNUS Error > {e}")

def start_magnus(cli_mode: bool = False, open_browser: bool = True):
    """Main start entrypoint for MAGNUS desktop assistant."""
    # 1. Lifecycle pre-flight checks
    summary = lifecycle.startup_checks()

    # 2. Start UI Server
    ui_server.start()

    # 3. Immediately launch browser window
    ui_url = f"http://{config.server_host}:{config.server_port}"
    if open_browser and not cli_mode and config.auto_open_browser:
        logger.info(f"Launching MAGNUS Desktop Interface: {ui_url}")
        open_ui_in_browser(ui_url)

    # 4. Start Wake Word Detector in background if enabled
    if config.voice_enabled and config.wake_word_enabled:
        wakeword_detector.start_listening(on_wake_word_command)

    if cli_mode:
        run_cli_loop()
    else:
        logger.info(f"MAGNUS is live and operational at {ui_url}")
        logger.info("Ready for voice and chat commands. Press Ctrl+C in this console to stop.")
        try:
            while True:
                time.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            lifecycle.shutdown()
