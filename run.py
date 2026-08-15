#!/usr/bin/env python3
"""
MAGNUS — Intelligent Voice Computer Assistant
Main execution runner.
"""

import sys
import argparse
from app.main import start_magnus
from app.config import config

def main():
    parser = argparse.ArgumentParser(description="MAGNUS — Intelligent Voice Computer Assistant")
    parser.add_argument("--cli", action="store_true", help="Run in interactive CLI terminal mode")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically launch UI in browser")
    parser.add_argument("--port", type=int, default=config.server_port, help="UI Server port")
    parser.add_argument("--host", type=str, default=config.server_host, help="UI Server host")
    
    args = parser.parse_args()

    if args.port:
        config.server_port = args.port
    if args.host:
        config.server_host = args.host

    start_magnus(
        cli_mode=args.cli,
        open_browser=not args.no_browser
    )

if __name__ == "__main__":
    main()
