"""Hide Claude while a game is in front.

The Claude desktop window can stay on top of everything and cover part of a
game, so mouse clicks (and accessibility mods that click) land on Claude
instead. This runs in the background and, twice a second:

- When a game is the window in front, any visible Claude window is minimised
  without taking the focus from the game.
- When that game closes, Claude windows it minimised are shown again.

A "game" is a window that fills its whole monitor (fullscreen or borderless),
or any window of a program named in games.txt (one exe name per line, for
games played in a window). Browsers, Explorer and video players that fill the
screen are left alone (see NOT_GAMES).

Start: hide_claude.cmd (no console window). Only one copy runs. Log:
hide_claude.log next to this file.
"""
import ctypes
import ctypes.wintypes as wt
import os
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixels, to compare with monitors
except Exception:
    user32.SetProcessDPIAware()

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "hide_claude.log")
GAMES_FILE = os.path.join(HERE, "games.txt")

CLAUDE_EXE = "claude.exe"
NOT_GAMES = {
    "explorer.exe", "claude.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe",
    "brave.exe", "vlc.exe", "mpc-hc64.exe", "wmplayer.exe", "applicationframehost.exe",
    "obs64.exe", "discord.exe", "steamwebhelper.exe", "battle.net.exe", "nvda.exe",
    "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "textinputhost.exe", "lockapp.exe", "windowsterminal.exe", "code.exe",
}
SW_SHOWMINNOACTIVE = 7
SW_SHOWNOACTIVATE = 4
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
MONITOR_DEFAULTTONEAREST = 2

user32.GetForegroundWindow.restype = wt.HWND
user32.MonitorFromWindow.restype = wt.HANDLE
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
EnumProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT),
                ("dwFlags", wt.DWORD)]


def log(message):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + message + "\n")


def process_of(hwnd):
    """(pid, exe name in lower case) of a window."""
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return pid.value, ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wt.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return pid.value, os.path.basename(buf.value).lower()
        return pid.value, ""
    finally:
        kernel32.CloseHandle(handle)


def process_alive(pid):
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = wt.DWORD()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return code.value == 259  # STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def rect_of(hwnd):
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def fills_monitor(hwnd):
    monitor = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    info = MONITORINFO(ctypes.sizeof(MONITORINFO))
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    left, top, right, bottom = rect_of(hwnd)
    return left <= m.left and top <= m.top and right >= m.right and bottom >= m.bottom


def listed_games():
    try:
        with open(GAMES_FILE, encoding="utf-8") as f:
            return {line.strip().lower() for line in f
                    if line.strip() and not line.lstrip().startswith("#")}
    except OSError:
        return set()


def game_in_front():
    """(pid, exe) of the game in front, or None."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    pid, exe = process_of(hwnd)
    if not exe or exe in NOT_GAMES:
        return None
    if exe in listed_games() or fills_monitor(hwnd):
        return pid, exe
    return None


def claude_windows():
    """Visible, not minimised top-level windows of the Claude desktop app."""
    found = []

    def visit(hwnd, _):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            left, top, right, bottom = rect_of(hwnd)
            if right - left > 200 and bottom - top > 200 and process_of(hwnd)[1] == CLAUDE_EXE:
                found.append(hwnd)
        return True

    user32.EnumWindows(EnumProc(visit), 0)
    return found


def already_running():
    kernel32.CreateMutexW.restype = wt.HANDLE
    already_running.mutex = kernel32.CreateMutexW(None, False, "Local\\HideClaudeInGames")
    return kernel32.GetLastError() == 183


def main():
    if already_running():
        return
    log("started")
    hidden = {}   # game pid -> (exe, [Claude windows hidden for it])
    while True:
        try:
            game = game_in_front()
            if game:
                pid, exe = game
                windows = claude_windows()
                for hwnd in windows:
                    user32.ShowWindow(hwnd, SW_SHOWMINNOACTIVE)
                if windows:
                    log(f"{exe} in front: minimised {len(windows)} Claude window(s)")
                    entry = hidden.setdefault(pid, (exe, []))
                    entry[1].extend(h for h in windows if h not in entry[1])
            for pid in [p for p in hidden if not process_alive(p)]:
                exe, windows = hidden.pop(pid)
                for hwnd in windows:
                    if user32.IsWindow(hwnd) and user32.IsIconic(hwnd):
                        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
                log(f"{exe} closed: showed Claude again")
        except Exception as e:  # keep running; pythonw has nowhere to print
            log(f"error {type(e).__name__}: {e}")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
