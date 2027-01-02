"""Quiz for a lesson: up to 4 questions, 4 options each.
Made once in English, translated into the lesson's language, then saved and reused."""
import hashlib
import json
import random
import re

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .services.llm import ask
from .services.translate import to_english, translate_many
from .student import _my_lessons

PROMPT = """You are a primary-school teacher. Grade level: {grade}.
Write 4 multiple-choice questions using ONLY the facts in the lesson below.
If the lesson is very short, write fewer questions. Use very simple English.
Return ONLY a JSON list, like this:
[{{"q": "question", "options": ["correct answer", "wrong", "wrong", "wrong"]}}]
Each question needs exactly 4 different short options, and the FIRST one must be correct.

Lesson: {text}"""


def _parse(raw):
    """Keep only well-formed questions from the AI reply."""
    match = re.search(r"\[.*\]", raw or "", re.S)
    items = json.loads(match.group(0)) if match else []
    good = []
    for item in items:
        if not isinstance(item, dict):
            continue
        q = str(item.get("q", "")).strip()
        options = [str(o).strip() for o in item.get("options") or []]
        if q and len(options) == 4 and all(options) and len(set(options)) == 4:
            good.append((q, options))
    return good[:4]


def _make(lesson):
    english = lesson.english.get("lesson") or to_english(lesson.simplified_text)
    questions = _parse(ask(PROMPT.format(grade=lesson.grade, text=english)))
    if not questions:
        raise RuntimeError("The AI did not return a usable quiz")

    flat = [text for q, options in questions for text in [q, *options]]
    done = []
    for i in range(0, len(flat), 5):  # one question and its 4 options at a time
        done += translate_many(flat[i:i + 5], lesson.language)

    quiz = []
    for i in range(0, len(done), 5):
        q, options = done[i], done[i + 1:i + 5]
        order = random.sample(range(4), 4)  # so the right answer is not always first
        quiz.append({"q": q, "options": [options[n] for n in order], "answer": order.index(0)})
    return quiz


def quiz(request, pk):
    lesson = get_object_or_404(_my_lessons(request), pk=pk)
    key = hashlib.sha256(f"{lesson.language}|{lesson.simplified_text}".encode()).hexdigest()
    saved = settings.BASE_DIR / "media" / "quiz" / f"{key}.json"
    try:
        if saved.exists():
            questions = json.loads(saved.read_text(encoding="utf-8"))
        else:
            questions = _make(lesson)
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_text(json.dumps(questions, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[quiz] {e}")
        return JsonResponse({"error": "busy"}, status=503)
    return JsonResponse({"questions": questions})