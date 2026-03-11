"""
Titu AI — Smart NLP Engine
Uses TF-IDF + cosine similarity to understand intent even from rephrased input.
Works 100% offline. No API key needed.
"""
import json
import pickle
import os
import random

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config as cfg


class SmartNLP:
    """TF-IDF intent classifier trained on intents.json patterns."""

    # How confident we must be to claim an intent match (0.0–1.0)
    THRESHOLD = 0.35

    def __init__(self, model_path: str | None = None):
        self.model_path = model_path or os.path.join(
            os.path.dirname(cfg.MODEL_FILE), "smart_model.pkl"
        )
        self.vectorizer: TfidfVectorizer | None = None
        self.pattern_vectors = None
        self.pattern_tags: list[str] = []
        self.tag_responses: dict[str, list[str]] = {}
        self.available = False
        self._load()

    # ── Public API ─────────────────────────────────────────────────
    def predict(self, text: str) -> tuple[str | None, float]:
        """
        Return (tag, confidence) for *text*, or (None, 0.0) if no match.
        """
        if not self.available or not text.strip():
            return None, 0.0

        vec = self.vectorizer.transform([text.lower()])
        sims = cosine_similarity(vec, self.pattern_vectors)[0]
        best_idx = int(np.argmax(sims))
        confidence = float(sims[best_idx])

        if confidence >= self.THRESHOLD:
            return self.pattern_tags[best_idx], confidence
        return None, confidence

    def respond(self, text: str) -> str | None:
        """Return a response string if an intent is matched, else None."""
        tag, confidence = self.predict(text)
        if tag and tag in self.tag_responses:
            return random.choice(self.tag_responses[tag])
        return None

    # ── Training ───────────────────────────────────────────────────
    @classmethod
    def train(cls, intents_path: str, save_path: str) -> "SmartNLP":
        """
        Train on intents.json patterns using TF-IDF and save the model.
        Returns a loaded SmartNLP instance.
        """
        with open(intents_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        patterns: list[str] = []
        tags: list[str] = []
        tag_responses: dict[str, list[str]] = {}

        for intent in data["intents"]:
            tag = intent["tag"]
            tag_responses[tag] = intent.get("responses", [])
            for pattern in intent.get("pattern", []):
                augmented = cls._augment(pattern)
                for p in augmented:
                    patterns.append(p.lower())
                    tags.append(tag)

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            analyzer="word",
            sublinear_tf=True,
        )
        pattern_vectors = vectorizer.fit_transform(patterns)

        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        payload = {
            "vectorizer": vectorizer,
            "pattern_vectors": pattern_vectors,
            "pattern_tags": tags,
            "tag_responses": tag_responses,
        }
        with open(save_path, "wb") as f:
            pickle.dump(payload, f)

        print(f"  ✓ SmartNLP trained on {len(patterns)} patterns ({len(tag_responses)} tags) → {save_path}")

        instance = cls.__new__(cls)
        instance.model_path = save_path
        instance.vectorizer = vectorizer
        instance.pattern_vectors = pattern_vectors
        instance.pattern_tags = tags
        instance.tag_responses = tag_responses
        instance.available = True
        return instance

    # ── Private helpers ────────────────────────────────────────────
    def _load(self):
        """Load a previously trained model from disk."""
        if not os.path.exists(self.model_path):
            print(f"  ⚠ SmartNLP model not found at {self.model_path}. Run --train first.")
            return
        try:
            with open(self.model_path, "rb") as f:
                payload = pickle.load(f)
            self.vectorizer = payload["vectorizer"]
            self.pattern_vectors = payload["pattern_vectors"]
            self.pattern_tags = payload["pattern_tags"]
            self.tag_responses = payload["tag_responses"]
            self.available = True
            print(f"  ✓ SmartNLP loaded ({len(set(self.pattern_tags))} intents)")
        except Exception as e:
            print(f"  ✗ SmartNLP load failed: {e}")

    @staticmethod
    def _augment(pattern: str) -> list[str]:
        """
        Simple synonym-level augmentation to double training coverage.
        Adds common paraphrases without needing any external library.
        """
        synonyms = {
            "tell me": ["give me", "show me", "list", "what are"],
            "suggest": ["recommend", "tell me about", "give me some"],
            "movies": ["films", "cinema", "movie"],
            "songs": ["music", "tracks", "tunes"],
            "comedy": ["funny", "humorous", "laugh"],
            "horror": ["scary", "spooky", "thriller"],
            "open": ["launch", "start", "run"],
        }
        results = [pattern]
        lower = pattern.lower()
        for key, values in synonyms.items():
            if key in lower:
                for v in values:
                    results.append(lower.replace(key, v))
        return list(set(results))
