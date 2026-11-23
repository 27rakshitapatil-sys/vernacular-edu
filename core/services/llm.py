import os
import time
import requests

# Gemini models, tried in order.
FALLBACK_MODELS = ["gemini-3.7-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"]
# Groq models, tried in order.
GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]

# Gemini models whose DAILY quota is used up (skipped until the server restarts)
_skip = set()


# ---------------------------------------------------------------- Gemini

def _retry_info(resp):
    """Read a 429 response: (seconds Gemini asks us to wait, is it a daily limit, message)."""
    wait, daily, msg = None, False, ""
    try:
        err = resp.json().get("error", {})
        msg = err.get("message", "")[:200]
        for d in err.get("details", []):
            if "retryDelay" in d:
                wait = float(str(d["retryDelay"]).rstrip("s"))
            for v in d.get("violations", []):
                if "PerDay" in v.get("quotaId", ""):
                    daily = True
    except Exception:
        pass
    return wait, daily, msg


def _gemini_call(model, key, prompt, timeout):
    """Try one Gemini model up to 2 times. Returns text, or None if it is busy."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}},
    }

    for attempt in range(2):
        start = time.time()
        try:
            resp = requests.post(url, headers={"x-goog-api-key": key},
                                 json=body, timeout=timeout)
        except requests.exceptions.RequestException as e:
            print(f"[gemini:{model}] request failed: {type(e).__name__}")
            continue

        print(f"[gemini:{model}] status {resp.status_code} in {time.time() - start:.1f}s")

        if resp.status_code == 400 and "generationConfig" in body:
            body.pop("generationConfig")
            continue

        if resp.status_code == 429:
            wait, daily, msg = _retry_info(resp)
            if daily:
                print(f"[gemini:{model}] daily quota used up, skipping it from now on")
                _skip.add(model)
                return None
            wait = 10 if wait is None else wait
            if attempt == 1 or wait > 40:
                return None
            print(f"[gemini:{model}] waiting {wait + 1:.0f}s as Gemini asked")
            time.sleep(wait + 1)
            continue

        if resp.status_code in (500, 503):
            time.sleep(2)
            continue

        resp.raise_for_status()
        parts = resp.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    return None


def _ask_gemini(prompt, key, timeout):
    models = [m for m in FALLBACK_MODELS if m not in _skip]
    preferred = os.environ.get("GEMINI_MODEL")
    if preferred and preferred not in FALLBACK_MODELS and preferred not in _skip:
        models.insert(0, preferred)
    elif preferred in models:
        models.remove(preferred)
        models.insert(0, preferred)

    for model in models:
        text = _gemini_call(model, key, prompt, timeout)
        if text is not None:
            return text
        print(f"[gemini] {model} is busy, trying next")
    return None


# ------------------------------------------------------------------ Groq

def _groq_call(model, key, prompt, timeout):
    """Try one Groq model up to 2 times. Returns text, or None if it is busy."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "reasoning_effort": "low",
        "max_completion_tokens": 3000,
    }

    for attempt in range(2):
        start = time.time()
        try:
            resp = requests.post(url, headers={"Authorization": f"Bearer {key}"},
                                 json=body, timeout=max(timeout, 45))
        except requests.exceptions.RequestException as e:
            print(f"[groq:{model}] request failed: {type(e).__name__}")
            continue

        print(f"[groq:{model}] status {resp.status_code} in {time.time() - start:.1f}s")

        if resp.status_code == 400 and "reasoning_effort" in body:
            body.pop("reasoning_effort")      # model rejected the setting, retry without it
            continue

        if resp.status_code == 429:
            try:
                wait = float(resp.headers.get("retry-after", 10))
            except ValueError:
                wait = 10
            if attempt == 1 or wait > 30:
                print(f"[groq:{model}] rate limited (wait {wait:.0f}s), giving up on it")
                return None
            print(f"[groq:{model}] waiting {wait + 1:.0f}s")
            time.sleep(wait + 1)
            continue

        if resp.status_code in (500, 503):
            time.sleep(2)
            continue

        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"] or ""

    return None


def _ask_groq(prompt, key, timeout):
    for model in GROQ_MODELS:
        text = _groq_call(model, key, prompt, timeout)
        if text is not None:
            return text
        print(f"[groq] {model} is busy, trying next")
    return None


# -------------------------------------------------------------- Public

def ask(prompt, timeout=30):
    """Send a prompt to an AI model and return the text reply.

    Returns None (mock mode) if no API key is set at all.
    Set LLM_PROVIDER=groq in .env to try Groq first; otherwise Gemini goes first.
    """
    gemini_key = os.environ.get("GEMINI_API_KEY")
    groq_key = os.environ.get("GROQ_API_KEY")
    if not gemini_key and not groq_key:
        return None

    if os.environ.get("LLM_PROVIDER", "").strip().lower() == "groq":
        order = ["groq", "gemini"]
    else:
        order = ["gemini", "groq"]

    for provider in order:
        if provider == "gemini" and gemini_key:
            text = _ask_gemini(prompt, gemini_key, timeout)
        elif provider == "groq" and groq_key:
            text = _ask_groq(prompt, groq_key, timeout)
        else:
            continue
        if text is not None:
            return text

    raise RuntimeError("The AI services are busy right now. Please try again in a minute.")