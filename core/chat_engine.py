"""
Titu AI — Unified Chat Engine.
Routes user input through: rule-based tools → Gemini LLM → ML intent → fallback.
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
from tools.calculator import calculate_with_steps
from tools.research import research
from tools.tasks import do_task
from tools.features import execute_feature
from tools.email_sender import send_email, parse_email_command
import config as cfg

# ── Regex patterns for rule-based routing ─────────────────────────
_CALC_RE = re.compile(r"^(calculate|calc|compute|solve)\s+(.+)$", re.IGNORECASE)
_WIKI_RE = re.compile(r"^(search|wikipedia|who is|what is|tell me about)\s+(.+)$", re.IGNORECASE)
_TASK_RE = re.compile(r"^(open|play|timer)\b(.+)?$", re.IGNORECASE)
_EMAIL_RE = re.compile(r"(?:send\s+)?email\s+(?:to\s+)?\S+@\S+", re.IGNORECASE)

# ── Best-friend style wrappers for tool responses ─────────────────
_CALC_INTROS = [
    "Alright, let me crunch those numbers for you! 🧮",
    "Easy peasy, here you go bro:",
    "Math time! Let me break it down:",
]

_SEARCH_INTROS = [
    "Let me look that up for you real quick! 🔍",
    "Ooh interesting topic, here's what I found:",
    "Here's the scoop on that, buddy:",
]

_TASK_INTROS = [
    "On it! 🚀",
    "Say no more, doing it right now!",
    "Consider it done, bro!",
]


class ChatEngine:
    """Central brain that handles every user message and returns a text reply."""

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        with open(cfg.INTENTS_FILE, "r", encoding="utf-8") as f:
            self.intents = json.load(f)

        # Load the PyTorch model as fallback
        try:
            data = torch.load(cfg.MODEL_FILE, map_location=self.device, weights_only=False)
            self.all_words = data["all_words"]
            self.tags = data["tags"]
            self.model = NeuralNet(
                data["input_size"], data["hidden_size"], data["output_size"]
            ).to(self.device)
            self.model.load_state_dict(data["model_state"])
            self.model.eval()
            self._ml_available = True
            print("  ✓ Neural net loaded")
        except Exception as e:
            print(f"  ✗ Neural net not available: {e}")
            self._ml_available = False

        # Initialize LLM engine (Gemini) — works silently in background
        self.llm = LLMEngine(api_key=cfg.GEMINI_API_KEY)

    # ── public API ────────────────────────────────────────────────
    def respond(self, user_text: str) -> str:
        """Return the bot's reply to *user_text*."""
        text = (user_text or "").strip()
        if not text:
            return "Bro, you didn't say anything! Hit me with a question 😄"

        # 1) Rule-based tools (calculator, open, play, search, email)
        reply = self._try_tools(text)
        if reply:
            return reply

        # 2) Gemini LLM — primary conversational engine (if available)
        if self.llm.available:
            reply = self.llm.ask(text)
            if reply:
                return reply

        # 3) ML intent classification (fallback / offline mode)
        if self._ml_available:
            reply = self._ml_route(text)
            if reply:
                return reply

        # 4) Ultimate fallback
        return (
            "Hmm, that's a tricky one yaar! 🤔 "
            "Try asking me to search something, do some math, tell the time, or open a website!"
        )

    # ── rule-based routing ────────────────────────────────────────
    def _try_tools(self, text: str) -> str | None:
        # Calculator
        m = _CALC_RE.match(text)
        if m:
            expr = m.group(2).strip()
            try:
                result, steps = calculate_with_steps(expr)
                intro = random.choice(_CALC_INTROS)
                lines = [intro, ""]
                lines.extend(f"  {s}" for s in steps)
                lines.append(f"\n✅ Final answer: {result}")
                return "\n".join(lines)
            except Exception as e:
                return f"Yaar, that math doesn't look right 😅 Error: {e}"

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
            intro = random.choice(_SEARCH_INTROS)
            info = research(topic)
            summary = info["summary"][:1800]
            return f"{intro}\n\n{summary}"

        # Task (open / play / timer)
        if _TASK_RE.match(text):
            intro = random.choice(_TASK_INTROS)
            result = do_task(text)
            return f"{intro} {result}"

        # Time / Date / Day (direct check)
        t = text.lower()
        if any(word in t for word in ["time", "samay", "clock"]):
            now = datetime.datetime.now().strftime("%I:%M %p")
            return f"It's {now} right now! ⏰"
        if any(word in t for word in ["date", "tarikh", "today's date"]):
            today = datetime.date.today().strftime("%B %d, %Y")
            return f"Today's date is {today} 📅"
        if any(word in t for word in ["day", "din", "what day"]):
            day = datetime.datetime.now().strftime("%A")
            return f"Today is {day}! 📆"

        return None

    # ── ML intent routing (fallback / offline) ────────────────────
    def _ml_route(self, text: str) -> str | None:
        tokens = tokenize(text)
        X = bag_of_words(tokens, self.all_words)
        X = X.reshape(1, X.shape[0])
        X = torch.from_numpy(X).to(self.device)

        with torch.no_grad():
            output = self.model(X)

        _, predicted = torch.max(output, dim=1)
        tag = self.tags[predicted.item()]

        probs = torch.softmax(output, dim=1)
        confidence = probs[0][predicted.item()].item()

        if confidence > cfg.CONFIDENCE_THRESHOLD:
            for intent in self.intents["intents"]:
                if tag == intent["tag"]:
                    reply = random.choice(intent["responses"])
                    # Handle special feature responses (Time, Date, Day)
                    feature_result = execute_feature(reply)
                    if feature_result:
                        return feature_result
                    return reply
        return None
