@echo off
rem Hides Claude while a game is in front (see hide_claude.py). Only one copy runs.
start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0hide_claude.py"
