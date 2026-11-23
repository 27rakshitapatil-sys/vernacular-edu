import re

from ..languages import LANGUAGES

# MyMemory wants full locale codes
MYMEMORY_CODES = {
    "kn": "kn-IN", "hi": "hi-IN", "mr": "mr-IN", "ta": "ta-IN", "te": "te-IN",
}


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


def _google_many(texts, target):
    from deep_translator import GoogleTranslator
    tr = GoogleTranslator(source="en", target=target)
    return [tr.translate(t) if t.strip() else "" for t in texts]


def _mymemory_many(texts, target):
    from deep_translator import MyMemoryTranslator
    tr = MyMemoryTranslator(source="en-US", target=MYMEMORY_CODES[target])
    out = []
    for t in texts:
        if not t.strip():
            out.append("")
            continue
        out.append(" ".join(tr.translate(piece) for piece in _chunks(t)))
    return out


def _gemini_many(texts, target):
    """Last backup: works only when the Gemini quota is available."""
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
    """Translate a list of English texts into kn/hi/mr/ta/te. Tries 3 services in order."""
    if target == "en":
        return list(texts)

    for name, func in (("google", _google_many),
                       ("mymemory", _mymemory_many),
                       ("gemini", _gemini_many)):
        try:
            result = func(list(texts), target)
            print(f"[translate] {len(texts)} pieces -> {target} via {name}")
            return result
        except Exception as e:
            print(f"[translate] {name} failed: {str(e)[:120]}")

    raise RuntimeError("All translation services failed.")


def translate(text, target, source="en"):
    """Translate one text (kept for any old code that calls translate())."""
    return translate_many([text], target)[0]