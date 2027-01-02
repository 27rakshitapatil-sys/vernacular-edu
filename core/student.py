from django.db.models import Q
from django.shortcuts import render, get_object_or_404

from .languages import LANGUAGES
from .live import ALL
from .models import Lesson, TeacherVideo


def _mine_or_shared(request, model):
    mine = Q(owner=request.user) | Q(shared_with=request.user)
    return model.objects.filter(pk__in=model.objects.filter(mine).values("pk"))


def _my_lessons(request):
    """Made by or shared with this user. Flagged lessons are hidden."""
    return _mine_or_shared(request, Lesson).exclude(status="flagged")


def home(request):
    lang = request.GET.get("language", "")
    lessons = _my_lessons(request)
    videos = _mine_or_shared(request, TeacherVideo)
    if lang in ALL:
        lessons = lessons.filter(language=lang)
        videos = videos.filter(language=lang)
    cards = [(l, LANGUAGES.get(l.language, (l.language, ""))[0]) for l in lessons[:50]]
    return render(request, "core/student.html", {
        "cards": cards,
        "videos": [(v, ALL.get(v.language, (v.language, ""))[0]) for v in videos[:50]],
        "languages": ALL,
        "selected": lang,
    })


def lesson(request, pk):
    item = get_object_or_404(_my_lessons(request), pk=pk)
    name, speech_lang = LANGUAGES.get(item.language, (item.language, "en-IN"))
    return render(request, "core/student_lesson.html", {
        "lesson": item,
        "language_name": name,
        "speech_lang": speech_lang,
        "questions": [q.strip() for q in item.questions.splitlines() if q.strip()],
    })