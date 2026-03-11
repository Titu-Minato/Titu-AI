"""
Titu AI — PC Automation Module  (Windows)
Controls the desktop via subprocess + pyautogui.
Guarded by config.ENABLE_AUTOMATION flag.
"""
import os
import subprocess
import datetime
import webbrowser

try:
    import pyautogui
    _PYAUTOGUI_OK = True
except ImportError:
    _PYAUTOGUI_OK = False

try:
    import psutil
    _PSUTIL_OK = True
except ImportError:
    _PSUTIL_OK = False

import config as cfg

# ── App name → executable map (Windows) ───────────────────────────
_APP_MAP = {
    "vs code":      "code",
    "vscode":       "code",
    "visual studio code": "code",
    "notepad":      "notepad",
    "calculator":   "calc",
    "paint":        "mspaint",
    "file explorer": "explorer",
    "explorer":     "explorer",
    "task manager": "taskmgr",
    "cmd":          "cmd",
    "powershell":   "powershell",
    "word":         "winword",
    "excel":        "excel",
    "powerpoint":   "powerpnt",
    "chrome":       "chrome",
    "firefox":      "firefox",
    "edge":         "msedge",
    "spotify":      "spotify",
    "discord":      "discord",
    "steam":        "steam",
    "vlc":          "vlc",
    "python":       "python",
}

_SITE_MAP = {
    "google":    "https://www.google.com",
    "youtube":   "https://www.youtube.com",
    "github":    "https://www.github.com",
    "gmail":     "https://mail.google.com",
    "maps":      "https://maps.google.com",
    "netflix":   "https://www.netflix.com",
    "amazon":    "https://www.amazon.in",
    "whatsapp":  "https://web.whatsapp.com",
}


def _check_enabled() -> bool:
    if not getattr(cfg, "ENABLE_AUTOMATION", True):
        return False
    return True


# ── App / browser control ──────────────────────────────────────────
def open_app(name: str) -> str:
    """Open a desktop application by name."""
    if not _check_enabled():
        return "Automation is disabled in config."

    key = name.strip().lower()

    # Try direct website first
    if key in _SITE_MAP:
        webbrowser.open(_SITE_MAP[key])
        return f"Opening {name} in your browser! 🌐"

    # Try app map
    exe = _APP_MAP.get(key)
    if exe:
        try:
            subprocess.Popen(exe, shell=True)
            return f"Launching {name}! 🚀"
        except Exception as e:
            return f"Couldn't open {name}: {e}"

    # Fallback: search as website
    webbrowser.open(f"https://www.google.com/search?q={name}")
    return f"Couldn't find {name} on your PC, searched Google instead! 🔍"


def open_website(url: str) -> str:
    """Open any URL in the default browser."""
    if not url.startswith("http"):
        url = f"https://{url}"
    webbrowser.open(url)
    return f"Opened {url} in your browser! 🌐"


# ── Volume control ─────────────────────────────────────────────────
def mute_volume() -> str:
    """Toggle system mute."""
    if not _check_enabled():
        return "Automation disabled."
    if _PYAUTOGUI_OK:
        pyautogui.press("volumemute")
        return "Toggled mute! 🔇"
    # Fallback via PowerShell
    _ps_run("(New-Object -ComObject WScript.Shell).SendKeys([char]173)")
    return "Toggled mute via system command! 🔇"


def volume_up(step: int = 10) -> str:
    """Increase volume by *step* taps."""
    if not _check_enabled():
        return "Automation disabled."
    if _PYAUTOGUI_OK:
        for _ in range(step):
            pyautogui.press("volumeup")
    return f"Volume up +{step}! 🔊"


def volume_down(step: int = 10) -> str:
    """Decrease volume by *step* taps."""
    if not _check_enabled():
        return "Automation disabled."
    if _PYAUTOGUI_OK:
        for _ in range(step):
            pyautogui.press("volumedown")
    return f"Volume down -{step}! 🔉"


# ── Keyboard / mouse ──────────────────────────────────────────────
def type_text(text: str) -> str:
    """Type text at the current cursor position."""
    if not _check_enabled():
        return "Automation disabled."
    if not _PYAUTOGUI_OK:
        return "pyautogui not available."
    import time
    time.sleep(0.5)   # give user time to focus target window
    pyautogui.write(text, interval=0.04)
    return f"Typed: '{text}' ⌨️"


def press_key(key: str) -> str:
    """Press a special key (e.g. 'enter', 'esc', 'f5')."""
    if not _check_enabled() or not _PYAUTOGUI_OK:
        return "Automation disabled or pyautogui not available."
    pyautogui.press(key)
    return f"Pressed {key}! ⌨️"


# ── Screenshot ────────────────────────────────────────────────────
def take_screenshot() -> str:
    """Save a screenshot to the Desktop."""
    if not _check_enabled():
        return "Automation disabled."
    if not _PYAUTOGUI_OK:
        return "pyautogui not available."
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(desktop, f"titu_screenshot_{ts}.png")
    img = pyautogui.screenshot()
    img.save(path)
    return f"Screenshot saved to Desktop as titu_screenshot_{ts}.png 📸"


# ── System control ────────────────────────────────────────────────
def lock_screen() -> str:
    if not _check_enabled():
        return "Automation disabled."
    _ps_run("rundll32.exe user32.dll,LockWorkStation")
    return "Screen locked! 🔒"


def minimize_all() -> str:
    if not _check_enabled():
        return "Automation disabled."
    if _PYAUTOGUI_OK:
        pyautogui.hotkey("win", "d")
    return "All windows minimized! 🪟"


def shutdown_pc(delay_sec: int = 60) -> str:
    if not _check_enabled():
        return "Automation disabled."
    os.system(f"shutdown /s /t {delay_sec}")
    return f"PC will shut down in {delay_sec} seconds. Type 'cancel shutdown' to abort! ⚠️"


def cancel_shutdown() -> str:
    os.system("shutdown /a")
    return "Shutdown cancelled! ✅"


# ── System info ───────────────────────────────────────────────────
def get_system_info() -> str:
    """Return a quick summary of CPU, RAM, and battery."""
    if not _PSUTIL_OK:
        return "psutil not installed."
    lines = []
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    lines.append(f"🖥️  CPU usage: {cpu}%")
    lines.append(f"💾  RAM: {ram.percent}% used ({ram.used // 1024**2} MB / {ram.total // 1024**2} MB)")
    try:
        bat = psutil.sensors_battery()
        if bat:
            lines.append(f"🔋  Battery: {bat.percent:.0f}% {'(charging)' if bat.power_plugged else '(discharging)'}")
    except Exception:
        pass
    return "\n".join(lines)


# ── Helpers ───────────────────────────────────────────────────────
def _ps_run(cmd: str):
    subprocess.run(["powershell", "-Command", cmd], capture_output=True)
