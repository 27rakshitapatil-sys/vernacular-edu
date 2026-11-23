from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import render, get_object_or_404
from .languages import LANGUAGES
from .services.translate import translate_many
from .services.pedagogy import generate, simplify, make_questions, make_story
from .models import Lesson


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


def history(request):
    lessons = Lesson.objects.all()[:50]
    return render(request, "core/history.html", {"lessons": lessons})

@require_POST
def part(request):
    """Return ONE part (lesson / questions / story), already translated."""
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
        return JsonResponse({"items": done, "speech_lang": LANGUAGES[lang][1]})
    except Exception as e:
        print(f"[error] {e}")
        return JsonResponse({"error": "busy"}, status=503)

@require_POST
def save(request):
    """Save a finished lesson (called by the page after all 3 parts arrive)."""
    text = request.POST.get("text", "")
    Lesson.objects.create(
        title=text.strip()[:60],
        language=request.POST.get("language", ""),
        grade=request.POST.get("grade", "2"),
        original_text=text,
        simplified_text=request.POST.get("lesson", ""),
        questions=request.POST.get("questions", ""),
        story=request.POST.get("story", ""),
    )
    return JsonResponse({"ok": True})