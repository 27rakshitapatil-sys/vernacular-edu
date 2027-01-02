from django.shortcuts import render, get_object_or_404

from .models import Lesson
from .student import _my_lessons


def page(request, pk):
    if request.user.is_superuser:
        allowed = Lesson.objects.filter(status__in=["approved", "edited"])
    elif request.user.is_staff:  # a teacher's own checked lessons
        allowed = Lesson.objects.filter(owner=request.user, status__in=["approved", "edited"])
    else:  # a student's own and shared lessons
        allowed = _my_lessons(request)
    lesson = get_object_or_404(allowed, pk=pk)

    # Primer: pick 6 different words from the lesson for reading and writing practice
    words = []
    for word in lesson.simplified_text.split():
        word = word.strip(".,!?;:\"'()-।*")
        if len(word) >= 3 and word not in words:
            words.append(word)

    return render(request, "core/worksheet.html", {
        "lesson": lesson,
        "words": words[:6],
        "questions": [q.strip() for q in lesson.questions.splitlines() if q.strip()],
    })