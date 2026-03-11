"""
Titu AI — Unified Chat Engine
Routing: rule-based tools → SmartNLP (TF-IDF, offline) → ML intent → Gemini (fallback) → default
"""
import re
import json
import random
import datetime

import numpy as np
import torch

from core.brain import NeuralNet
from core.nlp import bag_of_words, tokenize
from core.llm_engine import LLMEngine
from core.smart_nlp import SmartNLP
from tools.calculator import calculate_with_steps
from tools.research import research
from tools.tasks import do_task
from tools.features import execute_feature
from tools.email_sender import send_email, parse_email_command
import tools.memory as mem
import tools.automation as auto
import config as cfg

# ── Regex patterns for rule-based routing ─────────────────────────
_CALC_RE   = re.compile(r"^(calculate|calc|compute|solve)\s+(.+)$", re.IGNORECASE)
_WIKI_RE   = re.compile(r"^(search|wikipedia|who is|what is|tell me about)\s+(.+)$", re.IGNORECASE)
_TASK_RE   = re.compile(r"^(open|play|timer)\b(.+)?$", re.IGNORECASE)
_EMAIL_RE  = re.compile(r"(?:send\s+)?email\s+(?:to\s+)?\S+@\S+", re.IGNORECASE)

# Automation patterns (new)
_OPEN_RE   = re.compile(r"^(?:open|launch|start)\s+(.+)$", re.IGNORECASE)
_VOL_RE    = re.compile(r"^(mute|unmute|volume up|volume down|vol up|vol down)$", re.IGNORECASE)
_SHOT_RE   = re.compile(r"^(?:take (?:a )?)?screenshot$", re.IGNORECASE)
_LOCK_RE   = re.compile(r"^lock (?:the )?screen$", re.IGNORECASE)
_SYS_RE    = re.compile(r"(?:system|cpu|ram|battery|pc status|memory usage)", re.IGNORECASE)
_TYPE_RE   = re.compile(r"^type\s+(.+)$", re.IGNORECASE)

# ── Response intros ────────────────────────────────────────────────
_CALC_INTROS  = ["Alright, let me crunch those numbers! 🧮", "Easy peasy:", "Math time:"]
_SEARCH_INTROS = ["Let me look that up! 🔍", "Here's what I found:", "Here's the scoop:"]
_TASK_INTROS  = ["On it! 🚀", "Say no more, doing it!", "Consider it done!"]

_USER_ID = "default"  # single-user system


class ChatEngine:
    """Routes every message through: tools → SmartNLP → PyTorch → Gemini → fallback."""

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        with open(cfg.INTENTS_FILE, "r", encoding="utf-8") as f:
            self.intents = json.load(f)

        # ── SmartNLP (TF-IDF) — primary offline engine ─────────────
        self.smart = SmartNLP(cfg.SMART_MODEL_FILE)

        # ── PyTorch bag-of-words — secondary fallback ───────────────
        try:
            data = torch.load(cfg.MODEL_FILE, map_location=self.device, weights_only=False)
            self.all_words = data["all_words"]
            self.tags      = data["tags"]
            self.model     = NeuralNet(
                data["input_size"], data["hidden_size"], data["output_size"]
            ).to(self.device)
            self.model.load_state_dict(data["model_state"])
            self.model.eval()
            self._ml_available = True
            print("  ✓ PyTorch model loaded")
        except Exception as e:
            print(f"  ✗ PyTorch model not available: {e}")
            self._ml_available = False

        # ── Gemini LLM — silent internet backup ─────────────────────
        self.llm = LLMEngine(api_key=cfg.GEMINI_API_KEY)

    # ── Public API ─────────────────────────────────────────────────
    def respond(self, user_text: str) -> str:
        text = (user_text or "").strip()
        if not text:
            return "Bro, you didn't say anything! 😄"

        lower = text.lower()

        # 0) Memory recall / fact storage ───────────────────────────
        if mem.is_recall_request(lower):
            return mem.build_recall_response(_USER_ID)

        learned = mem.auto_learn(_USER_ID, text)
        if learned:
            return learned

        if any(p in lower for p in ["clear memory", "forget everything", "reset memory"]):
            mem.clear_memory(_USER_ID)
            return "Memory cleared! Fresh start 🗑️"

        # 1) Rule-based tools (calc, email, search, time, PC automation)
        reply = self._try_tools(text)
        if reply:
            return reply

        # 2) SmartNLP (TF-IDF cosine similarity) — no internet needed
        if self.smart.available:
            reply = self.smart.respond(text)
            if reply:
                feature_result = execute_feature(reply)
                return feature_result if feature_result else reply

        # 3) Gemini — silent internet backup (if available)
        if self.llm.available:
            reply = self.llm.ask(text)
            if reply:
                return reply

        # 4) PyTorch bag-of-words — tertiary fallback
        if self._ml_available:
            reply = self._ml_route(text)
            if reply:
                return reply

        # 5) Ultimate fallback
        return (
            "Hmm, that's a tricky one yaar! 🤔 "
            "Try asking me to open an app, do some math, tell the time, search something, "
            "or say 'what do you remember about me?' to check my memory!"
        )

    # ── Rule-based routing ─────────────────────────────────────────
    def _try_tools(self, text: str) -> str | None:
        # Calculator
        m = _CALC_RE.match(text)
        if m:
            try:
                result, steps = calculate_with_steps(m.group(2).strip())
                intro = random.choice(_CALC_INTROS)
                return intro + "\n" + "\n".join(f"  {s}" for s in steps) + f"\n✅ Answer: {result}"
            except Exception as e:
                return f"That math doesn't look right 😅 Error: {e}"

        # Email
        if _EMAIL_RE.search(text):
            email_data = parse_email_command(text)
            if email_data:
                result = send_email(
                    to_email=email_data["to"],
                    subject=email_data["subject"],
                    body=email_data["body"],
                )
                return f"📧 {result}"

        # Research / Wikipedia
        m = _WIKI_RE.match(text)
        if m:
            topic = m.group(2).strip()
            info = research(topic)
            return f"{random.choice(_SEARCH_INTROS)}\n\n{info['summary'][:1800]}"

        # PC Automation ─────────────────────────────────────────────
        # System info
        if _SYS_RE.search(text):
            return auto.get_system_info()

        # Open app / website
        m = _OPEN_RE.match(text)
        if m:
            name = m.group(1).strip()
            return auto.open_app(name)

        # Volume
        m = _VOL_RE.match(text)
        if m:
            cmd = m.group(1).lower()
            if "mute" in cmd or "unmute" in cmd:
                return auto.mute_volume()
            if "up" in cmd:
                return auto.volume_up()
            if "down" in cmd:
                return auto.volume_down()

        # Screenshot
        if _SHOT_RE.match(text):
            return auto.take_screenshot()

        # Lock screen
        if _LOCK_RE.match(text):
            return auto.lock_screen()

        # Type text
        m = _TYPE_RE.match(text)
        if m:
            return auto.type_text(m.group(1).strip())

        # Old task router (open / play / timer)
        if _TASK_RE.match(text) and not _OPEN_RE.match(text):
            intro = random.choice(_TASK_INTROS)
            return f"{intro} {do_task(text)}"

        # Time / Date / Day
        t = text.lower()
        if any(w in t for w in ["time", "samay", "clock", "baj"]):
            return f"It's {datetime.datetime.now().strftime('%I:%M %p')} right now! ⏰"
        if any(w in t for w in ["date", "tarikh", "today's date"]):
            return f"Today is {datetime.date.today().strftime('%B %d, %Y')} 📅"
        if any(w in t for w in ["day", "din", "what day"]):
            return f"Today is {datetime.datetime.now().strftime('%A')}! 📆"

        return None

    # ── PyTorch intent classifier (fallback) ───────────────────────
    def _ml_route(self, text: str) -> str | None:
        tokens = tokenize(text)
        X = bag_of_words(tokens, self.all_words)
        X = torch.from_numpy(X.reshape(1, -1)).to(self.device)

        with torch.no_grad():
            output = self.model(X)

        _, predicted = torch.max(output, dim=1)
        tag = self.tags[predicted.item()]
        confidence = torch.softmax(output, dim=1)[0][predicted.item()].item()

        if confidence > cfg.CONFIDENCE_THRESHOLD:
            for intent in self.intents["intents"]:
                if tag == intent["tag"]:
                    reply = random.choice(intent["responses"])
                    feature_result = execute_feature(reply)
                    return feature_result if feature_result else reply
        return None
