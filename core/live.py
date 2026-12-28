import time

from django.http import JsonResponse
from django.shortcuts import render

from .languages import LANGUAGES
from .services.translate import translate_many, to_english

# The 5 mother tongues plus English
ALL = {**LANGUAGES, "en": ("English", "en-IN")}


def page(request):
    if request.method == "POST":
        text = request.POST.get("text", "").strip()
        source = request.POST.get("source", "en")
        target = request.POST.get("language", "kn")
        if not text or source not in ALL or target not in ALL:
            return JsonResponse({"error": "empty"}, status=400)
        start = time.perf_counter()
        try:
            if source == target:
                result = text
            else:
                english = text if source == "en" else to_english(text)
                result = translate_many([english], target)[0]
        except Exception as e:
            print(f"[error] {e}")
            return JsonResponse({"error": "busy"}, status=503)
        return JsonResponse({
            "text": result,
            "seconds": round(time.perf_counter() - start, 2),
            "speech_lang": ALL[target][1],
        })
    return render(request, "core/live.html", {"languages": ALL})