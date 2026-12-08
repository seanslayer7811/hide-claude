@echo off
rem Makes "Hide Claude in games" start when you sign in to Windows, and starts it now.
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Hide Claude in games.cmd"
> "%STARTUP%" echo @start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0hide_claude.py"
start "" "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" "%~dp0hide_claude.py"
echo Hide Claude in games will now start with Windows, and is running.
