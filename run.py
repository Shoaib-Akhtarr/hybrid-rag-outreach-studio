"""
1-Click Launcher for AI Lead Personalizer & Campaign Engine.
Can be executed by clicking the ▶️ Play button in Visual Studio / VS Code.
"""

import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from run_personalizer import main

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
