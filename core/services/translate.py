import re
import time

from . import glossary
from ..languages import LANGUAGES

# MyMemory wants full locale codes
MYMEMORY_CODES = {
    "kn": "kn-IN", "hi": "hi-IN", "mr": "mr-IN", "ta": "ta-IN", "te": "te-IN",
}

# When Google refuses (too many requests), skip it until this time
_google_blocked_until = 0


def _chunks(text, limit=400):
    """Split long text at sentence ends (MyMemory accepts about 500 characters per request)."""
    sentences = re.split(r"(?<=[.!?।])\s+", text.strip())
    parts, current = [], ""
    for s in sentences:
        if current and len(current) + len(s) + 1 > limit:
            parts.append(current)
            current = s
        else:
            current = f"{current} {s}".strip()
    if current:
        parts.append(current)
    return parts or [text]


def _indictrans_many(texts, target):
    """Local IndicTrans2 server. Raises an error if it is off, so the next service runs."""
    import requests

    # the model works best one sentence at a time
    layout = [[re.split(r"(?<=[.!?])\s+", line.strip()) if line.strip() else []
               for line in t.split("\n")] for t in texts]
    sentences = [s for t in layout for line in t for s in line]
    if not sentences:
        return list(texts)

    response = requests.post("http://127.0.0.1:8001",
                             json={"texts": sentences, "target": target},
                             timeout=(1, 120))
    response.raise_for_status()
    done = iter(response.json()["translations"])

    return ["\n".join(" ".join(next(done) for _ in line) for line in t)
            for t in layout]


def _google_many(texts, target):
    global _google_blocked_until
    if time.time() < _google_blocked_until:
        raise RuntimeError("google cooling down")
    from deep_translator import GoogleTranslator
    tr = GoogleTranslator(source="en", target=target)
    out = []
    try:
        for t in texts:
            out.append(tr.translate(t) if t.strip() else "")
            time.sleep(0.5)  # stay under Google's request limit
    except Exception:
        _google_blocked_until = time.time() + 60  # skip Google for 1 minute
        raise
    return out


def _mymemory_many(texts, target):
    from concurrent.futures import ThreadPoolExecutor
    from deep_translator import MyMemoryTranslator

    def one(t):
        if not isinstance(t, str) or not t.strip():
            return ""
        tr = MyMemoryTranslator(source="en-US", target=MYMEMORY_CODES[target])
        return " ".join(tr.translate(piece) for piece in _chunks(t))

    with ThreadPoolExecutor(max_workers=5) as pool:
        return list(pool.map(one, texts))  # keeps the original order


def _gemini_many(texts, target):
    """Last backup: works only when the LLM quota is available."""
    import json
    from .llm import ask

    name = LANGUAGES[target][0]
    prompt = (
        f"Translate each text in the JSON list below into {name}. "
        f"Use simple words that a primary-school child would know. "
        f"Reply with ONLY a JSON list of strings, in the same order and with the same "
        f"number of items, written in {name} script. "
        f"No explanation, no pronunciation, no markdown.\n\n"
        f"{json.dumps(texts, ensure_ascii=False)}"
    )
    reply = ask(prompt)
    if reply is None:
        return [f"[MOCK {target}] {t}" for t in texts]

    reply = reply.strip()
    if reply.startswith("```"):
        reply = reply.strip("`")
        if reply.lower().startswith("json"):
            reply = reply[4:]
    result = json.loads(reply)
    if isinstance(result, list) and len(result) == len(texts):
        return [str(item) for item in result]
    raise ValueError("bad translation reply")


def translate_many(texts, target):
    """Translate English texts, using the teacher's saved fixes first."""
    if target == "en":
        return list(texts)
    from .memory import translate_with_memory
    return translate_with_memory(list(texts), target, _translate_new)


def _translate_new(texts, target):
    """Translate a list of English texts into kn/hi/mr/ta/te. Tries 4 services in order.
    Curriculum glossary terms are protected before translation and restored after."""
    # protect glossary terms
    protected, mappings = [], []
    for t in texts:
        p, m = glossary.protect(t, target)
        protected.append(p)
        mappings.append(m)

    for name, func in (("indictrans2", _indictrans_many),
                       ("google", _google_many),
                       ("mymemory", _mymemory_many),
                       ("gemini", _gemini_many)):
        try:
            # IndicTrans2 spells out the QZ codes, so it gets the original English
            send = texts if name == "indictrans2" else protected
            result = func(list(send), target)
            if name == "indictrans2":
                # if it did not use our curriculum word, fall back to the online services
                for r, m in zip(result, mappings):
                    if any(word not in r for word in m.values()):
                        raise ValueError("glossary word missing")
            print(f"[translate] {len(texts)} pieces -> {target} via {name}")
            # restore glossary terms and remove stray-script characters
            final = []
            for r, m in zip(result, mappings):
                r = glossary.restore(r, m)
                r = glossary.clean(r, target)
                final.append(r)
            return final
        except Exception as e:
            print(f"[translate] {name} failed: {str(e)[:120]}")

    raise RuntimeError("All translation services failed.")


def translate(text, target, source="en"):
    """Translate one text (kept for any old code that calls translate())."""
    return translate_many([text], target)[0]


# ---- Source-language detection and translation to English ----

SCRIPT_RANGES = [
    ("kn", r"[ಀ-೿]"),
    ("te", r"[ఀ-౿]"),
    ("ta", r"[஀-௿]"),
    ("hi", r"[ऀ-ॿ]"),   # Devanagari: Hindi or Marathi
]

MARATHI_WORDS = {"आहे", "आहेत", "आणि", "नाही", "होता", "होती", "होते", "मध्ये", "च्या", "आपण", "त्यांना"}
HINDI_WORDS = {"है", "हैं", "और", "नहीं", "था", "थी", "थे", "में", "का", "की", "के", "को", "यह", "वह", "से"}


def _devanagari_variant(text):
    """Devanagari is shared by Hindi and Marathi: decide by common function words."""
    words = re.findall(r"[ऀ-ॣ०-ॿ]+", text)
    mr = sum(1 for w in words if w in MARATHI_WORDS)
    hi = sum(1 for w in words if w in HINDI_WORDS)
    return "mr" if mr > hi else "hi"


def detect_lang(text):
    """Guess the language from the script. Returns kn/te/ta/hi/mr or 'en'."""
    best, best_count = "en", len(re.findall(r"[A-Za-z]", text))
    for code, pattern in SCRIPT_RANGES:
        n = len(re.findall(pattern, text))
        if n > best_count:
            best, best_count = code, n
    if best == "hi":
        return _devanagari_variant(text)   # Hindi or Marathi
    return best


def to_english(text):
    """If the text is not English, translate it to English. Tries 3 services."""
    code = detect_lang(text)
    if code == "en":
        return text

    pieces = _chunks(text)

    try:
        if time.time() < _google_blocked_until:
            raise RuntimeError("google cooling down")
        from deep_translator import GoogleTranslator
        tr = GoogleTranslator(source="auto", target="en")
        result = " ".join(tr.translate(p) for p in pieces)
        print(f"[to_english] {code} -> en via google")
        return result
    except Exception as e:
        print(f"[to_english] google failed: {str(e)[:120]}")

    try:
        from deep_translator import MyMemoryTranslator
        tr = MyMemoryTranslator(source=MYMEMORY_CODES[code], target="en-US")
        result = " ".join(tr.translate(p) for p in pieces)
        print(f"[to_english] {code} -> en via mymemory")
        return result
    except Exception as e:
        print(f"[to_english] mymemory failed: {str(e)[:120]}")

    from .llm import ask
    reply = ask("Translate this text into simple English. Reply with ONLY the "
                "English translation, nothing else.\n\n" + text)
    if reply is None:
        return text
    print(f"[to_english] {code} -> en via gemini/llm")
    return reply.strip()