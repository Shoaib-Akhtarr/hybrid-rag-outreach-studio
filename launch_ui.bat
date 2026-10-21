@echo off
title AI Lead Personalizer Studio
echo ===================================================================
echo     Launching AI Lead Personalizer Studio Web Interface...
echo ===================================================================
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe launch_ui.py
) else (
    python launch_ui.py
)
pause
