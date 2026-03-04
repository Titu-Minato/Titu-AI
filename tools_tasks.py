
"""
Simple 'do this task' executor for Titu.
Supports: opening websites, YouTube plays, timers, and launching apps (where paths are known).
Extend as needed.
"""
import webbrowser
import threading
import time
import os
from typing import Optional
try:
    import pywhatkit
except Exception:
    pywhatkit = None

def open_website(url: str):
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url} in your browser."

def play_on_youtube(query: str):
    if pywhatkit is None:
        return "pywhatkit not installed; cannot open YouTube directly."
    pywhatkit.playonyt(query)
    return f"Playing '{query}' on YouTube."

def set_timer(seconds: int):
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

def launch_app(path: str) -> str:
    try:
        os.startfile(path)  # Windows-specific
        return f"Launched: {path}"
    except Exception as e:
        return f"Couldn't launch app: {e}"

def do_task(text: str) -> str:
    t = text.lower().strip()
    if t.startswith("open "):
        site = t.replace("open ", "", 1).strip()
        # quick mapping for common sites
        mapping = {"google":"https://google.com", "youtube":"https://youtube.com", "gmail":"https://mail.google.com"}
        url = mapping.get(site, site)
        return open_website(url)

    if t.startswith("play "):
        query = t.replace("play ", "", 1).strip()
        return play_on_youtube(query)

    if t.startswith("timer "):
        try:
            num = int("".join(ch for ch in t if ch.isdigit()))
            return set_timer(num)
        except Exception:
            return "Please specify a number like 'timer 120' for 120 seconds."

    return "I can open websites, play YouTube, set a timer, or launch known apps. Try: 'open google', 'play lo-fi beats', 'timer 60'."
