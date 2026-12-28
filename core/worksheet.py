from django.shortcuts import render, get_object_or_404

from .models import Lesson


def page(request, pk):
    lesson = get_object_or_404(Lesson, pk=pk, status__in=["approved", "edited"])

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