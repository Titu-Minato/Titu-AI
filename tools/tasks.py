"""
Task executor for Titu AI.
Supports: opening websites, YouTube playback, timers, and app launching.
"""
import webbrowser
import threading
import time
import os

try:
    import pywhatkit
except ImportError:
    pywhatkit = None

_SITE_MAP = {
    "google": "https://google.com",
    "youtube": "https://youtube.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "chatgpt": "https://chat.openai.com",
    "whatsapp": "https://web.whatsapp.com",
}


def open_website(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url} in your browser."


def play_on_youtube(query: str) -> str:
    if pywhatkit is None:
        return "pywhatkit is not installed — cannot open YouTube directly."
    pywhatkit.playonyt(query)
    return f"Playing '{query}' on YouTube."


def set_timer(seconds: int) -> str:
    def _beep():
        time.sleep(max(0, seconds))
        try:
            import winsound
            winsound.Beep(1000, 700)
        except Exception:
            pass
        print("⏰ Timer done!")

    threading.Thread(target=_beep, daemon=True).start()
    return f"Timer set for {seconds} seconds."


def do_task(text: str) -> str:
    """Parse a task command and execute the appropriate action."""
    t = text.lower().strip()

    if t.startswith("open "):
        site = t.replace("open ", "", 1).strip()
        url = _SITE_MAP.get(site, site)
        return open_website(url)

    if t.startswith("play "):
        query = t.replace("play ", "", 1).strip()
        return play_on_youtube(query)

    if t.startswith("timer "):
        try:
            num = int("".join(ch for ch in t if ch.isdigit()))
            return set_timer(num)
        except ValueError:
            return "Please specify seconds, e.g. 'timer 120'."

    return (
        "I can open websites, play YouTube, set a timer, or launch apps. "
        "Try: 'open google', 'play lo-fi beats', 'timer 60'."
    )
