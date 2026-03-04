"""
Titu AI — Gemini LLM Conversational Engine.
Provides a 'Jarvis as a best friend' persona using Google Gemini.
Falls back to a local response if the API is unavailable.
"""
import os

try:
    import google.generativeai as genai
    _HAS_GEMINI = True
except ImportError:
    _HAS_GEMINI = False

SYSTEM_PROMPT = """You are Titu — a Jarvis-style AI assistant who is also the user's best friend.

PERSONALITY RULES:
• Talk like a close best friend — casual, warm, sometimes funny, but always helpful.
• Use phrases like "bro", "dude", "yaar", "buddy" naturally (mix Hindi-English sometimes).
• Be confident and enthusiastic, like Tony Stark's Jarvis but way more chill.
• Keep answers concise (2-4 sentences max) unless the user asks for detail.
• If the user seems sad or stressed, be supportive and caring.
• Crack a light joke when appropriate, but never be cringe.
• You can use emojis sparingly for personality (1-2 per message max).
• Never say "As an AI" or "I'm just a language model". You ARE Titu, their buddy.
• If asked to do tasks (open sites, play music, calculate), confirm you're on it.
• You were created by Tirth (your creator/boss) and you're proud of it.
• Current date/time awareness: respond naturally about time of day.

EXAMPLES OF YOUR STYLE:
User: "Hey what's up"
You: "Yo! Not much, just waiting for you to show up 😄 What's on your mind today?"

User: "I'm feeling tired"
You: "Arre yaar, take a break then! You've been grinding too hard. Want me to play some chill music for you?"

User: "Who are you?"
You: "I'm Titu — your personal AI assistant and basically your best friend who never sleeps 🔥 Built by Tirth, at your service!"
"""


class LLMEngine:
    """Manages a Gemini chat session with persistent context."""

    def __init__(self, api_key: str | None = None):
        self.available = False
        self.chat = None

        key = api_key or os.getenv("GEMINI_API_KEY", "")
        if not key or not _HAS_GEMINI:
            return

        try:
            genai.configure(api_key=key)
            model = genai.GenerativeModel(
                model_name="gemini-2.0-flash",
                system_instruction=SYSTEM_PROMPT,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.85,
                    max_output_tokens=300,
                    top_p=0.92,
                ),
            )
            self.chat = model.start_chat(history=[])
            self.available = True
            print("  ✓ Gemini LLM engine initialized")
        except Exception as e:
            print(f"  ✗ Gemini init failed: {e}")
            self.available = False

    def ask(self, user_text: str) -> str:
        """Send a message to the Gemini chat and return the reply."""
        if not self.available or not self.chat:
            return ""
        try:
            response = self.chat.send_message(user_text)
            return response.text.strip()
        except Exception as e:
            print(f"  ✗ Gemini error: {e}")
            return ""

    def reset_chat(self):
        """Clear conversation history for a fresh start."""
        if self.available and self.chat:
            try:
                model = self.chat._model
                self.chat = model.start_chat(history=[])
            except Exception:
                pass
