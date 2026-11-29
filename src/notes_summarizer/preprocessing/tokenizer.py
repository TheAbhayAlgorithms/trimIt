"""Offline tokenization, stopword filtering, and lightweight lemmatization."""

import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_TOKEN_RE = re.compile(r"[^\W_]+(?:[-'][^\W_]+)?", re.UNICODE)

_IRREGULAR_LEMMAS: dict[str, str] = {
    "ran": "run",
    "running": "run",
    "went": "go",
    "going": "go",
    "gone": "go",
    "did": "do",
    "done": "do",
    "made": "make",
    "making": "make",
    "built": "build",
    "building": "build",
    "wrote": "write",
    "written": "write",
    "writing": "write",
    "broken": "break",
    "took": "take",
    "taken": "take",
    "nodes": "node",
    "notes": "note",
    "items": "item",
    "tasks": "task",
}


def tokenize(text: str) -> list[str]:
    """Split text into lowercase alphanumeric tokens.

    Args:
        text: Input string.

    Returns:
        List of lowercase word tokens.
    """
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]


def remove_stopwords(tokens: list[str], language: str = "en") -> list[str]:
    """Filter out common stopwords for the configured language.

    Args:
        tokens: List of lowercase tokens.
        language: ISO language code (currently 'en' uses built-in English stopwords).

    Returns:
        Tokens with stopwords removed.
    """
    if language.lower().startswith("en"):
        return [tok for tok in tokens if tok not in ENGLISH_STOP_WORDS]
    return list(tokens)


def lemmatize_token(token: str) -> str:
    """Reduce a lowercase token to a simple base form without external corpora.

    Args:
        token: Lowercase word token.

    Returns:
        Normalized base form of the token.
    """
    if token in _IRREGULAR_LEMMAS:
        return _IRREGULAR_LEMMAS[token]
    if len(token) <= 3:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("ing") and len(token) > 5:
        base = token[:-3]
        if len(base) >= 2 and base[-1] == base[-2]:
            return base[:-1]
        return base
    if token.endswith("ed") and len(token) > 4:
        base = token[:-2]
        if len(base) >= 2 and base[-1] == base[-2]:
            return base[:-1]
        return base
    if token.endswith("es") and len(token) > 4 and token[-3] in "sxz":
        return token[:-2]
    if token.endswith("s") and not token.endswith("ss") and len(token) > 3:
        return token[:-1]
    return token


def normalize_tokens(
    text: str,
    language: str = "en",
    drop_stopwords: bool = True,
) -> list[str]:
    """Tokenize, optionally remove stopwords, and lemmatize text.

    Args:
        text: Input text.
        language: Language code for stopword filtering.
        drop_stopwords: Whether to remove stopwords.

    Returns:
        List of normalized base tokens.
    """
    tokens = tokenize(text)
    if drop_stopwords:
        tokens = remove_stopwords(tokens, language=language)
    return [lemmatize_token(tok) for tok in tokens]
