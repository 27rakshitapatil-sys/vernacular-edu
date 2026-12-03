import json
import re

from .llm import ask

# Strict rule for the lesson and the questions: stay inside the teacher's text
GROUND = (
    "Use ONLY the facts, topic and words found in the lesson text below. "
    "Do NOT add new facts, names, places or unrelated topics. "
    "Write in English."
)

# Story rule: a child character is allowed, but the facts must come from the lesson
STORY_RULES = (
    "Write a short story for children (4-5 simple sentences) with a child character "
    "(use a common Indian first name) in an everyday scene. "
    "The story must be about the lesson's topic, and every fact in it must come from "
    "the lesson text. Do NOT just repeat or summarize the lesson: tell it as a story "
    "with a beginning, a middle and an end. Write in English."
)

PROMPT = """You are a primary-school teacher. Grade level: {grade}.

Lesson text: {text}

Return ONLY valid JSON with these keys:
"simplified": the lesson rewritten in very simple short sentences using only the facts in the lesson text,
"questions": a list of 3 short questions that can be answered from the lesson text,
"story": """ + '"' + STORY_RULES + '"'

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

def _as_text(value):
    """Model output can be a string, a list or a dict: always return one string."""
    if isinstance(value, list):
        return " ".join(_as_text(v) for v in value if v)
    if isinstance(value, dict):
        return " ".join(_as_text(v) for v in value.values() if v)
    return str(value or "").strip()


def _as_questions(value):
    if isinstance(value, str):
        value = value.splitlines()
    out = []
    for q in value or []:
        q = re.sub(r"^[\s\-\*\d\.\)]+", "", _as_text(q)).strip()
        if q:
            out.append(q)
    return out[:3]

def generate(text, grade=2):
    raw = ask(PROMPT.format(grade=grade, text=text))

    # No API key set: mock mode so the app still runs
    if raw is None:
        return {**MOCK, "simplified": text}

    data = _parse_json(raw)
    return {
        "simplified": _as_text(data.get("simplified")) or text,
        "questions": _as_questions(data.get("questions")),
        "story": _as_text(data.get("story")),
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


# ---- Three small requests instead of one big one ----

def simplify(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"{GROUND}\n"
        f"Rewrite this lesson in very simple short sentences. "
        f"Return ONLY the rewritten text, nothing else.\n\n{text}"
    )
    if raw is None:  # mock mode (no API key)
        return text
    return raw.strip()


def make_questions(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"{GROUND}\n"
        f"Write exactly 3 short questions that can be answered directly from this "
        f"lesson text. Return ONLY the 3 questions, one per line, no numbering.\n\n{text}"
    )
    if raw is None:
        return MOCK["questions"]
    lines = [re.sub(r"^[\s\-\*\d\.\)]+", "", l).strip() for l in raw.splitlines()]
    return [l for l in lines if l][:3]


def make_story(text, grade=2):
    raw = ask(
        f"You are a primary-school teacher. Grade level: {grade}.\n"
        f"{STORY_RULES}\n"
        f"Return ONLY the story.\n\n"
        f"Lesson text: {text}"
    )
    if raw is None:
        return MOCK["story"]
    return raw.strip()