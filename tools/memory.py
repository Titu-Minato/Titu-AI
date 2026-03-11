"""
Titu AI — Long-Term Memory (SQLite)
Persists facts and conversations across restarts.
"""
import sqlite3
import datetime
import os
import re

# DB stored inside data/ folder
_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "memory.db"
)

# ── Patterns to auto-extract facts from natural speech ────────────
_FACT_PATTERNS = [
    (r"my name is (.+)", "name"),
    (r"i(?:'m| am) (.+?) years old", "age"),
    (r"my birthday is (.+)", "birthday"),
    (r"my birth ?date is (.+)", "birthday"),
    (r"i (?:love|like|enjoy) (.+)", "likes"),
    (r"i (?:hate|dislike|don't like) (.+)", "dislikes"),
    (r"i work (?:at|in|for) (.+)", "workplace"),
    (r"i live in (.+)", "location"),
    (r"my favourite (.+?) is (.+)", None),          # key = favourite_<thing>
    (r"my favorite (.+?) is (.+)", None),
    (r"remember that (.+)", "note"),
    (r"don't forget (.+)", "note"),
]

_RECALL_KEYWORDS = [
    "what did i tell you", "do you remember", "what do you know about me",
    "what's my name", "when is my birthday", "what do i like",
    "recall", "my memory", "what did we talk about",
]


def _conn() -> sqlite3.Connection:
    return sqlite3.connect(_DB_PATH)


def init_db():
    """Create tables if they don't exist yet."""
    os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                id         INTEGER PRIMARY KEY,
                user_id    TEXT    NOT NULL,
                key        TEXT    NOT NULL,
                value      TEXT    NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, key)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id         INTEGER PRIMARY KEY,
                user_id    TEXT    NOT NULL,
                role       TEXT    NOT NULL,
                content    TEXT    NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.commit()


# ── Facts CRUD ─────────────────────────────────────────────────────
def set_fact(user_id: str, key: str, value: str):
    """Store or update a fact about the user."""
    with _conn() as c:
        c.execute(
            """INSERT INTO facts (user_id, key, value, updated_at)
               VALUES (?,?,?,?)
               ON CONFLICT(user_id, key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
            (user_id, key.strip().lower(), value.strip(), datetime.datetime.utcnow()),
        )
        c.commit()


def get_fact(user_id: str, key: str) -> str | None:
    """Retrieve a stored fact."""
    with _conn() as c:
        row = c.execute(
            "SELECT value FROM facts WHERE user_id=? AND key=?",
            (user_id, key.strip().lower()),
        ).fetchone()
    return row[0] if row else None


def get_all_facts(user_id: str) -> dict:
    """Return all stored facts as a dict."""
    with _conn() as c:
        rows = c.execute(
            "SELECT key, value FROM facts WHERE user_id=?", (user_id,)
        ).fetchall()
    return {r[0]: r[1] for r in rows}


def delete_fact(user_id: str, key: str):
    with _conn() as c:
        c.execute("DELETE FROM facts WHERE user_id=? AND key=?", (user_id, key))
        c.commit()


def clear_memory(user_id: str):
    """Wipe all memory for a user."""
    with _conn() as c:
        c.execute("DELETE FROM facts WHERE user_id=?", (user_id,))
        c.execute("DELETE FROM conversations WHERE user_id=?", (user_id,))
        c.commit()


# ── Conversation log ───────────────────────────────────────────────
def log_message(user_id: str, role: str, content: str):
    """Log a message (role = 'user' or 'assistant')."""
    with _conn() as c:
        c.execute(
            "INSERT INTO conversations (user_id, role, content, created_at) VALUES (?,?,?,?)",
            (user_id, role, content, datetime.datetime.utcnow()),
        )
        c.commit()


def get_recent_conversations(user_id: str, days: int = 3, limit: int = 10) -> list[dict]:
    """Return recent conversation turns."""
    cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=days)
    with _conn() as c:
        rows = c.execute(
            """SELECT role, content, created_at FROM conversations
               WHERE user_id=? AND created_at>?
               ORDER BY created_at DESC LIMIT ?""",
            (user_id, cutoff, limit),
        ).fetchall()
    return [{"role": r[0], "content": r[1], "at": r[2]} for r in reversed(rows)]


# ── Auto-extract facts from text ───────────────────────────────────
def auto_learn(user_id: str, text: str) -> str | None:
    """
    Detect facts in free text and store them.
    Returns a confirmation message if something was learned, else None.
    """
    lower = text.lower().strip()

    for pattern, key in _FACT_PATTERNS:
        m = re.search(pattern, lower)
        if m:
            if key is None:  # "my favourite X is Y" pattern
                # group(1) = thing, group(2) = value
                try:
                    thing = m.group(1).strip()
                    value = m.group(2).strip()
                    actual_key = f"favourite_{thing}"
                except IndexError:
                    continue
            else:
                actual_key = key
                value = m.group(1).strip()

            set_fact(user_id, actual_key, value)
            return f"Got it! I'll remember that {actual_key.replace('_', ' ')} is {value} 📝"

    return None


def is_recall_request(text: str) -> bool:
    """Return True if the user is asking Titu to recall something."""
    lower = text.lower()
    return any(kw in lower for kw in _RECALL_KEYWORDS)


def build_recall_response(user_id: str) -> str:
    """Build a summary of what Titu knows about the user."""
    facts = get_all_facts(user_id)
    recent = get_recent_conversations(user_id, days=3, limit=6)

    lines = []
    if facts:
        lines.append("Here's what I remember about you 🧠:")
        for k, v in facts.items():
            lines.append(f"  • {k.replace('_', ' ').title()}: {v}")
    else:
        lines.append("I don't have any specific facts stored about you yet!")

    if recent:
        lines.append("\nRecent conversation highlights:")
        for turn in recent[-4:]:
            prefix = "You" if turn["role"] == "user" else "I"
            lines.append(f"  [{turn['at'][:10]}] {prefix}: {turn['content'][:80]}")

    return "\n".join(lines)


# Run init on import to make sure DB exists
init_db()
