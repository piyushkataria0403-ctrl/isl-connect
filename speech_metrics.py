"""Bounded offline transcript scoring without external dependencies."""
import unicodedata

MAX_CHARACTERS = 20_000
MAX_WORDS = 2_000
MAX_COMPARISONS = 1_000_000
APOSTROPHES = {"'", "’"}


def _validate_letters(text):
    """Restrict this benchmark to Latin and Devanagari letter names."""
    for char in text:
        if char.isalpha() and not unicodedata.name(char, "").startswith(
            ("LATIN ", "DEVANAGARI ")
        ):
            raise ValueError("Unsupported script for word scoring")


def tokens(text):
    """Ignore internal apostrophes; other punctuation separates words."""
    if not isinstance(text, str):
        raise TypeError("Transcript must be a string")
    if len(text) > MAX_CHARACTERS:
        raise ValueError("Transcript exceeds character limit")
    text = unicodedata.normalize("NFC", text.casefold())
    if len(text) > MAX_CHARACTERS:
        raise ValueError("Normalized transcript exceeds character limit")
    _validate_letters(text)
    result = []
    for i, char in enumerate(text):
        if (char in APOSTROPHES and 0 < i < len(text) - 1
                and text[i - 1].isalpha() and text[i + 1].isalpha()):
            continue
        result.append(" " if unicodedata.category(char).startswith("P") else char)
    words = "".join(result).split()
    if len(words) > MAX_WORDS:
        raise ValueError("Transcript exceeds word limit")
    return words


def edit_distance(reference, hypothesis):
    """Levenshtein distance with bounded work and linear memory."""
    if not isinstance(reference, (list, tuple)) or not isinstance(hypothesis, (list, tuple)):
        raise TypeError("Expected token sequences")
    if max(len(reference), len(hypothesis)) > MAX_WORDS:
        raise ValueError("Token sequence exceeds word limit")
    if len(reference) * len(hypothesis) > MAX_COMPARISONS:
        raise ValueError("Comparison exceeds work limit")
    for word in (*reference, *hypothesis):
        if not isinstance(word, str):
            raise TypeError("Tokens must be strings")
    if sum(map(len, reference)) > MAX_CHARACTERS or sum(map(len, hypothesis)) > MAX_CHARACTERS:
        raise ValueError("Token sequence exceeds character limit")
    if len(hypothesis) > len(reference):
        reference, hypothesis = hypothesis, reference
    row = list(range(len(hypothesis) + 1))
    for i, a in enumerate(reference, 1):
        new = [i]
        for j, b in enumerate(hypothesis, 1):
            new.append(min(row[j] + 1, new[-1] + 1,
                           row[j - 1] + (a != b)))
        row = new
    return row[-1]


def score(reference, hypothesis):
    """Score space-delimited English, Hindi and Hinglish. Require a nonempty reference."""
    ref, hyp = tokens(reference), tokens(hypothesis)
    if not ref:
        raise ValueError("Reference must contain words")
    errors = edit_distance(ref, hyp)
    return {"errors": errors, "reference_words": len(ref),
            "wer": errors / len(ref)}
