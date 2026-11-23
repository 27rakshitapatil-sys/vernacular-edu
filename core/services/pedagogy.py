import json
import re

from .llm import ask

PROMPT = """You are a primary-school teacher. Grade level: {grade}.
Lesson text: {text}

Return ONLY valid JSON with these keys:
"simplified": the lesson rewritten in very simple short sentences,
"questions": a list of 3 short questions to check understanding,
"story": a 4-5 sentence simple story that teaches the same idea."""

MOCK = {
    "simplified": None,  # filled with the original text in mock mode
    "questions": ["Question 1?", "Question 2?", "Question 3?"],
    "story": "This is a mock story.",
}


def _parse_json(raw):
    """Parse model output as JSON, tolerating ```json fences and extra text."""
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.S)
        if match:
            return json.loads(match.group(0))
        raise


def generate(text, grade=2):
    raw = ask(PROMPT.format(grade=grade, text=text))

    # No GEMINI_API_KEY set: mock mode so the app still runs
    if raw is None:
        return {**MOCK, "simplified": text}

    data = _parse_json(raw)
    return {
        "simplified": data.get("simplified", text),
        "questions": data.get("questions", [])[:3],
        "story": data.get("story", ""),
    }

def generate_translated(text, target, grade=2):
    """Simplify a lesson, then translate everything into the target language."""
    from .translate import translate_many

    data = generate(text, grade)
    questions = data["questions"]

    # One call: [simplified, q1, q2, q3, story]
    parts = [data["simplified"], *questions, data["story"]]
    translated = translate_many(parts, target)

    return {
        "simplified": translated[0],
        "questions": translated[1:1 + len(questions)],
        "story": translated[-1],
    }

# ---- Step 30: three small requests instead of one big one ----

def simplify(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"Rewrite this lesson in very simple short sentences. "
        f"Return ONLY the rewritten text, nothing else.\n\n{text}"
    )
    if raw is None:  # mock mode (no API key)
        return text
    return raw.strip()


def make_questions(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"Write exactly 3 short questions to check understanding of this lesson. "
        f"Return ONLY the 3 questions, one per line, no numbering.\n\n{text}"
    )
    if raw is None:
        return MOCK["questions"]
    lines = [re.sub(r"^[\s\-\*\d\.\)]+", "", l).strip() for l in raw.splitlines()]
    return [l for l in lines if l][:3]


def make_story(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"Write a simple story of 4-5 short sentences that teaches the same idea "
        f"as this lesson. Return ONLY the story.\n\n{text}"
    )
    if raw is None:
        return MOCK["story"]
    return raw.strip()