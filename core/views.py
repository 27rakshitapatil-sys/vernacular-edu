from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.db.models import Count, Avg
from .languages import LANGUAGES
from .services.translate import translate_many, to_english
from .services.pedagogy import generate, simplify, make_questions, make_story
from .models import Lesson, TeacherVideo
from .services import memory


def index(request):
    context = {"languages": LANGUAGES}

    if request.method == "POST":
        text = request.POST["text"]
        lang = request.POST["language"]
        grade = int(request.POST.get("grade", 2))

        # Remember what the teacher entered so the form stays filled
        context["text"] = text
        context["selected_lang"] = lang
        context["grade"] = grade

        try:
            lesson = generate(text, grade)

            # Translate everything in ONE call: [lesson, question 1-3, story]
            pieces = [lesson["simplified"]] + lesson["questions"] + [lesson["story"]]
            done = translate_many(pieces, lang)

            context["result"] = {
                "simplified": done[0],
                "questions": done[1:-1],
                "story": done[-1],
                "speech_lang": LANGUAGES[lang][1],
            }
            Lesson.objects.create(
                owner=request.user,
                title=text.strip()[:60],
                language=lang,
                grade=str(grade),
                original_text=text,
                simplified_text=done[0],
                questions="\n".join(done[1:-1]),
                story=done[-1],
            )
        except Exception as e:
            print(f"[error] {e}")
            context["error"] = ("Sorry, the AI service is busy right now. "
                                "Please wait a minute and try again.")

    return render(request, "core/index.html", context)


def _own(request, model):
    """Each teacher sees only their own work. The admin (superuser) sees all."""
    if request.user.is_superuser:
        return model.objects.all()
    return model.objects.filter(owner=request.user)


def history(request):
    lessons = _own(request, Lesson)[:50]
    videos = _own(request, TeacherVideo)[:50]
    return render(request, "core/history.html", {"lessons": lessons, "videos": videos})


@require_POST
def english(request):
    """Translate the teacher's text to English if it is in another language."""
    text = request.POST.get("text", "")
    try:
        return JsonResponse({"text": to_english(text)})
    except Exception as e:
        print(f"[error] {e}")
        return JsonResponse({"error": "busy"}, status=503)


@require_POST
def part(request):
    """Return ONE part (lesson / questions / story): translated + the English original."""
    text = request.POST.get("text", "")
    lang = request.POST.get("language", "kn")
    grade = int(request.POST.get("grade", 2))
    which = request.POST.get("part")

    try:
        if which == "lesson":
            pieces = [simplify(text, grade)]
        elif which == "questions":
            pieces = make_questions(text, grade)
        elif which == "story":
            pieces = [make_story(text, grade)]
        else:
            return JsonResponse({"error": "bad part"}, status=400)

        done = translate_many(pieces, lang)
        return JsonResponse({
            "items": done,
            "english": pieces,
            "speech_lang": LANGUAGES[lang][1],
        })
    except Exception as e:
        print(f"[error] {e}")
        return JsonResponse({"error": "busy"}, status=503)


@require_POST
def save(request):
    """Save a finished lesson (called by the page after all 3 parts arrive)."""
    text = request.POST.get("text", "")
    latency = request.POST.get("latency_ms", "")
    lesson_txt = request.POST.get("lesson", "")
    questions_txt = request.POST.get("questions", "")
    story_txt = request.POST.get("story", "")
    lesson = Lesson.objects.create(
        owner=request.user,
        title=text.strip()[:60],
        language=request.POST.get("language", ""),
        grade=request.POST.get("grade", "2"),
        original_text=text,
        simplified_text=lesson_txt,
        questions=questions_txt,
        story=story_txt,
        machine_lesson=lesson_txt,
        machine_questions=questions_txt,
        machine_story=story_txt,
        english_json=request.POST.get("english", ""),
        latency_ms=int(latency) if latency.isdigit() else None,
    )
    return JsonResponse({"ok": True, "id": lesson.id})

def remember_fixes(lesson, simplified, questions, story):
    """Call before the lesson is overwritten: compares old text with the teacher's."""
    english = lesson.english  # English version saved with the lesson

    def text_of(value):
        if isinstance(value, list):
            return " ".join(value)
        return value or ""

    lang = lesson.language
    memory.learn(text_of(english.get("lesson")), lesson.simplified_text, simplified, lang)
    memory.learn(text_of(english.get("story")), lesson.story, story, lang)

    en_q = english.get("questions") or []
    old_q = [q for q in lesson.questions.splitlines() if q.strip()]
    new_q = [q for q in questions.splitlines() if q.strip()]
    if isinstance(en_q, list) and len(en_q) == len(old_q) == len(new_q):
        for e, old, new in zip(en_q, old_q, new_q):
            memory.learn(e, old, new, lang)


def review(request, pk):
    """Teacher reviews one lesson: approve, edit, or flag."""
    lesson = get_object_or_404(_own(request, Lesson), pk=pk)

    if request.method == "POST":
        action = request.POST.get("action", "save")
        new_simplified = request.POST.get("simplified_text", "").strip()
        new_questions = request.POST.get("questions", "").strip()
        new_story = request.POST.get("story", "").strip()

        changed = (new_simplified != lesson.simplified_text.strip()
                   or new_questions != lesson.questions.strip()
                   or new_story != lesson.story.strip())

        if action != "flag" and changed:
            remember_fixes(lesson, new_simplified, new_questions, new_story)

        lesson.simplified_text = new_simplified
        lesson.questions = new_questions
        lesson.story = new_story
        lesson.teacher_note = request.POST.get("teacher_note", "").strip()

        rating = request.POST.get("rating", "")
        lesson.rating = int(rating) if rating.isdigit() and 1 <= int(rating) <= 5 else None
        lesson.feedback_comment = request.POST.get("feedback_comment", "").strip()

        if action == "flag":
            lesson.status = "flagged"
        elif action == "approve":
            lesson.status = "edited" if changed else "approved"
        elif changed:
            lesson.status = "edited"

        lesson.reviewed_at = timezone.now()
        lesson.save()
        return redirect(f"/review/{lesson.id}/?saved=1")

    return render(request, "core/review.html", {
        "lesson": lesson,
        "saved": request.GET.get("saved"),
    })


def evaluation(request):
    """Numbers for the project report."""
    lessons = Lesson.objects.all()
    total = lessons.count()
    by_status = {r["status"]: r["n"] for r in lessons.values("status").annotate(n=Count("id"))}
    pending = by_status.get("pending", 0)
    approved = by_status.get("approved", 0)
    edited = by_status.get("edited", 0)
    flagged = by_status.get("flagged", 0)
    reviewed = total - pending

    def pct(n, d):
        return round(100 * n / d, 1) if d else 0

    rated = lessons.exclude(rating__isnull=True)
    avg_rating = rated.aggregate(a=Avg("rating"))["a"]
    avg_lat = lessons.exclude(latency_ms__isnull=True).aggregate(a=Avg("latency_ms"))["a"]

    stats = {
        "total": total, "pending": pending, "approved": approved,
        "edited": edited, "flagged": flagged, "reviewed": reviewed,
        "approved_pct": pct(approved, reviewed),
        "edited_pct": pct(edited, reviewed),
        "flagged_pct": pct(flagged, reviewed),
        "rated": rated.count(),
        "avg_rating": round(avg_rating, 2) if avg_rating else None,
        "avg_latency": round(avg_lat / 1000, 1) if avg_lat else None,
    }
    by_language = lessons.values("language").annotate(n=Count("id"), r=Avg("rating"))
    comments = lessons.exclude(feedback_comment="")[:10]
    return render(request, "core/evaluation.html", {
        "stats": stats, "by_language": by_language, "comments": comments,
    })