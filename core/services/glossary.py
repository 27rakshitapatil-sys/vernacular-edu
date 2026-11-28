import re
from core.models import GlossaryTerm

# Unicode blocks to strip when they don't belong to the target language
TARGET_RANGE = {
    "kn": (0x0C80, 0x0CFF),
    "hi": (0x0900, 0x097F),
    "mr": (0x0900, 0x097F),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
}
BAD_RANGES = [
    (0x0400, 0x052F),   # Cyrillic
    (0x0590, 0x06FF),   # Hebrew, Arabic
    (0x0900, 0x0DFF),   # Indic (target script is allowed back in below)
    (0x0E00, 0x0EFF),   # Thai, Lao
    (0x3000, 0x9FFF),   # CJK
    (0xAC00, 0xD7AF),   # Hangul
]


def protect(text, target):
    """Swap glossary terms for safe tokens before translation."""
    mapping = {}
    terms = list(GlossaryTerm.objects.all())
    terms.sort(key=lambda t: len(t.english), reverse=True)
    for i, term in enumerate(terms):
        tr = getattr(term, target, "")
        if not tr:
            continue
        pattern = re.compile(r"\b" + re.escape(term.english) + r"\b", re.I)
        if pattern.search(text):
            token = f"QZ{i}QZ"
            text = pattern.sub(token, text)
            mapping[token] = tr
    return text, mapping


def restore(text, mapping):
    """Put the curriculum translations back after translation."""
    for token, tr in mapping.items():
        pattern = r"\s*".join(re.escape(c) for c in token)
        text = re.sub(pattern, tr, text, flags=re.I)
        # join Kannada case endings that the translator split off with a space
        text = re.sub(re.escape(tr) + r"\s+(ನಲ್ಲಿ|ಗಾಗಿ|ಗೆ|ಇಂದ|ಅನ್ನು)", tr + r"\1", text)
    return text


def clean(text, target):
    """Remove characters from scripts that don't belong to the target language."""
    lo, hi = TARGET_RANGE.get(target, (0, 0))
    out = []
    for ch in text:
        o = ord(ch)
        if lo <= o <= hi:
            out.append(ch)
        elif any(a <= o <= b for a, b in BAD_RANGES):
            continue
        else:
            out.append(ch)
    return "".join(out)