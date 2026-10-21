"""
1-Click Launcher for AI Lead Personalizer Studio Web UI.
Starts FastAPI + Uvicorn server and automatically opens the user's default browser.
"""

import os
import sys
import time
import socket
import webbrowser
import threading

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import uvicorn
from web_app import app


def find_available_port(start_port: int = 8000, max_attempts: int = 20) -> int:
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start_port


def open_browser_delayed(url: str, delay: float = 1.0):
    def _open():
        time.sleep(delay)
        print(f"🌐 Opening default browser at {url} ...")
        webbrowser.open(url)

    thread = threading.Thread(target=_open, daemon=True)
    thread.start()


def main():
    host = "127.0.0.1"
    port = find_available_port(8000)
    url = f"http://{host}:{port}"

    print("=" * 68)
    print("      🎯 AI LEAD PERSONALIZER & OUTREACH STUDIO WEB UI")
    print("=" * 68)
    print(f"  • Local Web Server: {url}")
    print("  • Engine: Multi-Channel B2B Personalization (LinkedIn & Cold Email)")
    print("  • Press CTRL+C in this terminal anytime to stop the server.")
    print("=" * 68)

    # Launch browser automatically
    open_browser_delayed(url, delay=1.2)

    # Run Uvicorn
    try:
        uvicorn.run(app, host=host, port=port, log_level="info")
    except KeyboardInterrupt:
        print("\nServer stopped. Happy prospecting!")


if __name__ == "__main__":
    main()
