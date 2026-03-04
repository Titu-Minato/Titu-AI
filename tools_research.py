
"""
Lightweight research helper for Titu.
Tries Wikipedia first (summary). Optionally falls back to duckduckgo_search if available.
"""
from typing import Dict, Any
from speak import Say

def research(query: str) -> Dict[str, Any]:
    query = (query or "").strip()
    summary = None
    source = None
    tried = []

    # Try Wikipedia
    try:
        import wikipedia
        wikipedia.set_lang("en")
        summary = wikipedia.summary(query, auto_suggest=True, sentences=5)
        source = "wikipedia"
        tried.append("wikipedia")
    except Exception as e:
        tried.append(f"wikipedia_error:{e}")

    # Try duckduckgo_search (optional)
    if summary is None:
        try:
            from duckduckgo_search import DDGS
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))
            if results:
                # stitch brief notes
                bullets = []
                for r in results:
                    t = r.get("title") or ""
                    s = r.get("body") or ""
                    bullets.append(f"- {t}: {s}")
                summary = "Here are key points I found:\n" + "\n".join(bullets)
                source = "duckduckgo"
                tried.append("duckduckgo")
        except Exception as e:
            tried.append(f"duckduckgo_error:{e}")

    if summary is None:
        summary = "I couldn't fetch a summary right now. I did try Wikipedia and DuckDuckGo. You can say: 'open google for <topic>' and I'll open it in your browser."
        source = "none"

    return {"query": query, "summary": summary, "source": source, "tried": tried}
