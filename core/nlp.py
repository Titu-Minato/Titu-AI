"""
NLP utilities — tokenize, stem, bag-of-words.
"""
import numpy as np
import nltk
from nltk.stem.porter import PorterStemmer

_stemmer = PorterStemmer()


def tokenize(sentence: str) -> list[str]:
    """Split sentence into word tokens."""
    return nltk.word_tokenize(sentence)


def stem(word: str) -> str:
    """Reduce word to its root form."""
    return _stemmer.stem(word.lower())


def bag_of_words(tokenized_sentence: list[str], vocabulary: list[str]) -> np.ndarray:
    """Create a bag-of-words vector for *tokenized_sentence* against *vocabulary*."""
    sentence_words = [stem(w) for w in tokenized_sentence]
    bag = np.zeros(len(vocabulary), dtype=np.float32)
    for idx, w in enumerate(vocabulary):
        if w in sentence_words:
            bag[idx] = 1.0
    return bag
