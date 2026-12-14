"""Offline transcript scoring. No audio, network or third-party dependencies."""
import unicodedata


def tokens(text):
    """Preserve Indic combining marks and script; ignore punctuation."""
    text = unicodedata.normalize("NFC", text).casefold()
    return "".join(" " if unicodedata.category(c).startswith("P") else c
                   for c in text).split()


def edit_distance(reference, hypothesis):
    """Levenshtein distance using linear memory."""
    row = list(range(len(hypothesis) + 1))
    for i, a in enumerate(reference, 1):
        new = [i]
        for j, b in enumerate(hypothesis, 1):
            new.append(min(row[j] + 1, new[-1] + 1,
                           row[j - 1] + (a != b)))
        row = new
    return row[-1]


def score(reference, hypothesis):
    """Return counts and WER as a fraction; reject empty references."""
    ref, hyp = tokens(reference), tokens(hypothesis)
    if not ref:
        raise ValueError("Reference must contain words")
    errors = edit_distance(ref, hyp)
    return {"errors": errors, "reference_words": len(ref),
            "wer": errors / len(ref)}
