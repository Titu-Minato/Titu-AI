"""
Titu AI — Multi-Step Task Queue
Lets Titu execute a sequence of sub-tasks one by one with voice/text feedback.
Usage:
    queue = TaskQueue(speak_fn=tts.say)
    queue.add_task("open_app", {"name": "vs code"})
    queue.add_task("type_text", {"text": "hello world"})
    queue.run()
"""
import threading
import time
from typing import Callable

import tools.automation as auto


# Map of action names → automation functions + required kwargs
_ACTION_MAP = {
    "open_app":      (auto.open_app,       ["name"]),
    "open_website":  (auto.open_website,   ["url"]),
    "mute_volume":   (auto.mute_volume,    []),
    "volume_up":     (auto.volume_up,      []),
    "volume_down":   (auto.volume_down,    []),
    "type_text":     (auto.type_text,      ["text"]),
    "press_key":     (auto.press_key,      ["key"]),
    "screenshot":    (auto.take_screenshot,[]),
    "lock_screen":   (auto.lock_screen,    []),
    "minimize_all":  (auto.minimize_all,   []),
    "system_info":   (auto.get_system_info,[]),
    "shutdown":      (auto.shutdown_pc,    []),
    "cancel_shutdown":(auto.cancel_shutdown,[]),
}


class Task:
    def __init__(self, action: str, kwargs: dict, delay: float = 0.5):
        self.action = action
        self.kwargs = kwargs
        self.delay = delay  # seconds to wait before running


class TaskQueue:
    def __init__(self, speak_fn: Callable[[str], None] | None = None):
        """
        speak_fn: optional callable that Titu uses to report progress aloud.
        """
        self._queue: list[Task] = []
        self._speak = speak_fn or print
        self._thread: threading.Thread | None = None
        self._running = False

    # ── Public API ─────────────────────────────────────────────────
    def add(self, action: str, kwargs: dict | None = None, delay: float = 0.5):
        """Queue a single task."""
        self._queue.append(Task(action, kwargs or {}, delay))

    def run_async(self):
        """Execute the queue in a background thread."""
        if self._running:
            return
        self._thread = threading.Thread(target=self._run_all, daemon=True)
        self._thread.start()

    def run(self):
        """Execute the queue synchronously (blocking)."""
        self._run_all()

    def clear(self):
        self._queue.clear()

    def is_running(self) -> bool:
        return self._running

    # ── Internal ───────────────────────────────────────────────────
    def _run_all(self):
        self._running = True
        total = len(self._queue)
        for idx, task in enumerate(self._queue, 1):
            if total > 1:
                self._speak(f"Step {idx} of {total}: executing {task.action}…")
            time.sleep(task.delay)

            fn, _ = _ACTION_MAP.get(task.action, (None, None))
            if fn is None:
                self._speak(f"Unknown action: {task.action}")
                continue

            try:
                result = fn(**task.kwargs)
                self._speak(result or "Done!")
            except Exception as e:
                self._speak(f"Step {idx} failed: {e}")

        if total > 1:
            self._speak("All steps completed successfully! ✅")
        self._queue.clear()
        self._running = False


# ── Natural-language task parser ───────────────────────────────────
import re

_COMPOUND_SPLITS = re.compile(
    r"\band\b|\bthen\b|\bafter that\b|\bnext\b", re.IGNORECASE
)

_STEP_PATTERNS = [
    # open <app/site>
    (re.compile(r"open (.+)", re.I),       "open_app",    lambda m: {"name": m.group(1).strip()}),
    # type <text>
    (re.compile(r"type (.+)", re.I),       "type_text",   lambda m: {"text": m.group(1).strip()}),
    # visit/go to <url>
    (re.compile(r"(?:visit|go to) (.+)", re.I), "open_website", lambda m: {"url": m.group(1).strip()}),
    # screenshot
    (re.compile(r"(?:take )?screenshot", re.I), "screenshot", lambda m: {}),
    # mute
    (re.compile(r"mute", re.I),            "mute_volume", lambda m: {}),
    # volume up
    (re.compile(r"volume up", re.I),       "volume_up",   lambda m: {}),
    # volume down
    (re.compile(r"volume down", re.I),     "volume_down", lambda m: {}),
    # lock screen
    (re.compile(r"lock (?:the )?screen", re.I), "lock_screen", lambda m: {}),
    # minimize
    (re.compile(r"minimize (?:all )?windows?", re.I), "minimize_all", lambda m: {}),
    # system info
    (re.compile(r"(?:system|cpu|ram|battery) (?:info|status|usage)", re.I), "system_info", lambda m: {}),
    # shutdown
    (re.compile(r"shut ?down(?: in (\d+) seconds?)?", re.I), "shutdown",
     lambda m: {"delay_sec": int(m.group(1)) if m.group(1) else 60}),
]


def parse_compound_command(text: str) -> TaskQueue | None:
    """
    Split a compound command like "Open VS Code then type hello" into
    a TaskQueue. Returns None if no automation steps were found.
    """
    steps_text = [s.strip() for s in _COMPOUND_SPLITS.split(text) if s.strip()]
    tasks = []
    for step in steps_text:
        for pat, action, kw_fn in _STEP_PATTERNS:
            m = pat.search(step)
            if m:
                tasks.append((action, kw_fn(m)))
                break

    if not tasks:
        return None

    q = TaskQueue()
    for action, kwargs in tasks:
        q.add(action, kwargs, delay=1.0)
    return q
