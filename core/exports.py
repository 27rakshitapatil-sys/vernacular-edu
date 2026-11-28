import csv

from django.http import HttpResponse

from .models import Lesson


def export_csv(request):
    """Download all saved lessons as a CSV file (opens correctly in Excel, Kannada included)."""
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="vidyavaani_lessons.csv"'
    resp.write("﻿")  # BOM so Excel reads Kannada/Hindi/Tamil/Telugu correctly

    w = csv.writer(resp)
    w.writerow([
        "id", "created_at", "title", "language", "grade", "status",
        "rating", "feedback_comment", "latency_seconds", "teacher_note",
        "original_text", "lesson", "questions", "story",
    ])
    for l in Lesson.objects.all().order_by("id"):
        w.writerow([
            l.id,
            l.created_at.strftime("%Y-%m-%d %H:%M"),
            l.title,
            l.language,
            l.grade,
            l.status,
            l.rating if l.rating is not None else "",
            l.feedback_comment,
            round(l.latency_ms / 1000, 1) if l.latency_ms is not None else "",
            l.teacher_note,
            l.original_text,
            l.simplified_text,
            l.questions,
            l.story,
        ])
    return resp