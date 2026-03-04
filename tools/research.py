"""
Research helper for Titu AI.
Tries Wikipedia first, then DuckDuckGo as fallback.
"""
from typing import Any


def research(query: str) -> dict[str, Any]:
    """Return {"query", "summary", "source", "tried"} for the given topic."""
    query = (query or "").strip()
    summary = None
    source = None
    tried = []

    # ── Wikipedia ─────────────────────────────────────────────────
    try:
        import wikipedia
        wikipedia.set_lang("en")
        summary = wikipedia.summary(query, auto_suggest=True, sentences=5)
        source = "wikipedia"
        tried.append("wikipedia")
    except Exception as e:
        tried.append(f"wikipedia_error:{e}")

    # ── DuckDuckGo (fallback) ─────────────────────────────────────
    if summary is None:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))
            if results:
                bullets = [f"- {r.get('title', '')}: {r.get('body', '')}" for r in results]
                summary = "Here are key points I found:\n" + "\n".join(bullets)
                source = "duckduckgo"
                tried.append("duckduckgo")
        except Exception as e:
            tried.append(f"duckduckgo_error:{e}")

    if summary is None:
        summary = (
            "I couldn't fetch a summary right now. "
            "You can say 'open google for <topic>' and I'll open it in your browser."
        )
        source = "none"

    return {"query": query, "summary": summary, "source": source, "tried": tried}
