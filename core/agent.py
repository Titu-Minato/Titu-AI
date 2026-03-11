"""
Titu AI — Autonomous Agent Core
Runs as a background thread: listens → decides → acts → speaks → repeats.
Launch with: python main.py --agent
"""
import threading
import time
import re
import random

import config as cfg


# ── Phrases ───────────────────────────────────────────────────────
_WAKE_WORDS = ["hey titu", "wake up titu", "titu", "uth ja", "jaag ja", "wake up"]
_SLEEP_WORDS = ["goodbye", "bye", "good night", "goodnight", "alvida", "go to sleep",
                "sleep titu", "freeze", "stop listening"]


class TituAgent:
    """
    The main autonomous Jarvis agent.

    Flow:
        sleeping → (clap or wake word) → awake → listen → decide → respond → listen …
        awake    → (sleep word)        → sleeping
    """

    def __init__(self):
        self.state = "sleeping"     # "sleeping" | "awake"
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        # ── Lazy-load heavy components ─────────────────────────────
        self._engine = None     # ChatEngine (loaded on first use)
        self._memory = None     # memory module
        self._tts = None        # TTS speaker
        self._task_q = None     # task queue class

        print("\n  ╔══════════════════════════════════════╗")
        print("  ║   TITU AGENT — Background Mode       ║")
        print("  ║   Clap twice or say 'Hey Titu'       ║")
        print("  ╚══════════════════════════════════════╝\n")

    # ── Public controls ────────────────────────────────────────────
    def start(self):
        """Start the agent in a background daemon thread."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._main_loop, daemon=True, name="TituAgent")
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    # ── Lazy loaders ───────────────────────────────────────────────
    def _get_engine(self):
        if self._engine is None:
            from core.chat_engine import ChatEngine
            self._engine = ChatEngine()
        return self._engine

    def _get_tts(self):
        if self._tts is None:
            import pyttsx3
            self._tts = pyttsx3.init()
            self._tts.setProperty("rate", 175)
            voices = self._tts.getProperty("voices")
            # Prefer a male voice
            for v in voices:
                if "david" in v.name.lower() or "male" in v.name.lower():
                    self._tts.setProperty("voice", v.id)
                    break
        return self._tts

    def _get_memory(self):
        if self._memory is None:
            import tools.memory as mem
            self._memory = mem
        return self._memory

    # ── TTS helper ─────────────────────────────────────────────────
    def speak(self, text: str):
        """Speak *text* aloud using pyttsx3."""
        print(f"\n  🔊 Titu: {text}\n")
        try:
            tts = self._get_tts()
            tts.say(text)
            tts.runAndWait()
        except Exception as e:
            print(f"  ✗ TTS error: {e}")

    # ── Listen helper ──────────────────────────────────────────────
    def listen(self, timeout: int = 5, phrase_limit: int = 10) -> str | None:
        """
        Listen from microphone and return transcribed text, or None on failure.
        Uses Vosk offline first, falls back to Google Speech Recognition.
        """
        try:
            from tools.voice import listen_from_mic
            result = listen_from_mic(timeout=timeout, phrase_limit=phrase_limit)
            if result.get("success"):
                text = result.get("text", "").strip()
                if text:
                    print(f"  🎤 You: {text}")
                    return text
        except Exception as e:
            print(f"  ✗ Listen error: {e}")
        return None

    # ── Decision engine ────────────────────────────────────────────
    def _decide_and_respond(self, text: str) -> str:
        """
        Route user input through the decision tree and return a reply string.
        Priority:
            1. Memory recall / fact storage
            2. Multi-step automation (compound commands)
            3. Single automation command
            4. ChatEngine (SmartNLP → PyTorch → Gemini fallback)
        """
        mem = self._get_memory()
        lower = text.lower()

        # 1) Memory: recall
        if mem.is_recall_request(lower):
            return mem.build_recall_response("default")

        # 2) Memory: auto-learn facts
        learned = mem.auto_learn("default", text)
        if learned:
            return learned

        # 3) Clear memory command
        if any(p in lower for p in ["clear memory", "forget everything", "reset memory"]):
            mem.clear_memory("default")
            return "Memory cleared! I've forgotten everything. Fresh start! 🗑️"

        # 4) System info
        _SYS_RE = re.compile(r"(?:system|cpu|ram|battery|memory usage|pc status)", re.I)
        if _SYS_RE.search(lower):
            from tools.automation import get_system_info
            return get_system_info()

        # 5) Multi-step compound command
        from core.task_queue import parse_compound_command, _COMPOUND_SPLITS
        if _COMPOUND_SPLITS.search(lower):
            q = parse_compound_command(lower)
            if q:
                q_instance = q
                q_instance._speak = self.speak
                q_instance.run_async()
                return "On it! Running your multi-step command in the background 🚀"

        # 6) Single automation commands
        _AUTO_RE = re.compile(
            r"^(?:open|launch|start|mute|volume up|volume down|screenshot|"
            r"take a screenshot|lock (?:the )?screen|minimize|shut ?down|"
            r"go to|visit|type)\b",
            re.IGNORECASE
        )
        if _AUTO_RE.match(lower):
            from core.task_queue import parse_compound_command
            q = parse_compound_command(lower)
            if q and q._queue:
                result = []
                for task in q._queue:
                    from tools import automation as auto
                    fn_tuple = __import__("core.task_queue", fromlist=["_ACTION_MAP"])._ACTION_MAP.get(task.action)
                    if fn_tuple:
                        fn, _ = fn_tuple
                        try:
                            result.append(fn(**task.kwargs))
                        except Exception as e:
                            result.append(f"Error: {e}")
                return " | ".join(r for r in result if r)

        # 7) ChatEngine (SmartNLP → PyTorch → Gemini)
        engine = self._get_engine()
        return engine.respond(text)

    # ── Main agent loop ────────────────────────────────────────────
    def _main_loop(self):
        """Infinite loop: sleep → listen for wake → process → respond → loop."""

        # Startup greeting when agent first wakes up via code
        time.sleep(1)

        while not self._stop_event.is_set():
            if self.state == "sleeping":
                self._sleeping_loop()
            else:
                self._awake_loop()

    def _sleeping_loop(self):
        """
        While sleeping: listen in short bursts for a wake word.
        Also polls clap events if ClapDetector is available.
        """
        print("  💤 Titu is sleeping… say 'Hey Titu' or clap to wake up.")
        while not self._stop_event.is_set() and self.state == "sleeping":
            text = self.listen(timeout=4, phrase_limit=4)
            if text:
                lower = text.lower()
                if any(w in lower for w in _WAKE_WORDS):
                    self._wake()
                    return
            time.sleep(0.3)     # short pause to avoid tight loop

    def _awake_loop(self):
        """
        While awake: continuous listen → process → speak → listen cycle.
        """
        mem = self._get_memory()

        while not self._stop_event.is_set() and self.state == "awake":
            text = self.listen(timeout=7, phrase_limit=12)

            if not text:
                continue    # background noise / silence, keep listening

            lower = text.lower()

            # Check for sleep command
            if any(w in lower for w in _SLEEP_WORDS):
                self._sleep()
                return

            # Check for wake word (was already awake, acknowledge)
            if any(w in lower for w in _WAKE_WORDS) and len(text.split()) <= 3:
                self.speak("Yeah, I'm right here bro! What do you need? 😎")
                continue

            # Log user message to memory
            mem.log_message("default", "user", text)

            # Decide and respond
            reply = self._decide_and_respond(text)

            # Log and speak reply
            mem.log_message("default", "assistant", reply)
            self.speak(reply)

    def _wake(self):
        self.state = "awake"
        print("  🔥 Titu is now AWAKE!")
        self.speak(random.choice([
            "I'm awake bro! What do you need? 🔥",
            "Ready! Hit me with it! 💪",
            "Yep, right here! What's up?",
            "Woken up and ready to roll!",
        ]))

    def _sleep(self):
        self.state = "sleeping"
        print("  💤 Titu going to sleep…")
        self.speak(random.choice([
            "Alright, going to sleep. Clap or say my name to wake me! 👋",
            "Taking a nap! Say 'Hey Titu' when you need me 😴",
            "Goodnight! I'll be here when you need me.",
        ]))
