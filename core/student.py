from django.shortcuts import render, get_object_or_404

from .languages import LANGUAGES
from .models import Lesson

# Students only see lessons that a teacher has checked
CHECKED = ["approved", "edited"]


def home(request):
    lang = request.GET.get("language", "")
    lessons = Lesson.objects.filter(status__in=CHECKED)
    if lang in LANGUAGES:
        lessons = lessons.filter(language=lang)
    cards = [(l, LANGUAGES.get(l.language, (l.language, ""))[0]) for l in lessons[:50]]
    return render(request, "core/student.html", {
        "cards": cards,
        "languages": LANGUAGES,
        "selected": lang,
    })


def lesson(request, pk):
    item = get_object_or_404(Lesson, pk=pk, status__in=CHECKED)
    name, speech_lang = LANGUAGES.get(item.language, (item.language, "en-IN"))
    return render(request, "core/student_lesson.html", {
        "lesson": item,
        "language_name": name,
        "speech_lang": speech_lang,
        "questions": [q.strip() for q in item.questions.splitlines() if q.strip()],
    })