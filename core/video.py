"""Teacher video -> captions and voice in the student's language."""
import asyncio
import hashlib
import json
import os

import requests
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render

from .live import ALL
from .models import TeacherVideo
from .student import _mine_or_shared
from .services.translate import translate_many

GROQ_AUDIO = "https://api.groq.com/openai/v1/audio/"
MAX_MB = 25  # limit of the free Groq plan
TYPES = (".flac", ".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".ogg", ".wav", ".webm")


def _listen(video, spoken, target):
    """Ask Whisper for timed sentences.
    Same language as the student: write down the words as spoken.
    Otherwise: get English, which we then translate."""
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing in .env")

    data = {"model": "whisper-large-v3", "response_format": "verbose_json"}
    same = spoken == target and target != "en"
    if same:
        data["language"] = spoken

    response = requests.post(
        GROQ_AUDIO + ("transcriptions" if same else "translations"),
        headers={"Authorization": f"Bearer {key}"},
        files={"file": (video.name, video.read())},
        data=data,
        timeout=300,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Speech service error {response.status_code}: {response.text[:200]}")

    segments = [s for s in response.json().get("segments", [])
                if s.get("text", "").strip() and s.get("no_speech_prob", 0) < 0.8]
    return segments, same


# Free Microsoft voices used by the edge-tts package
VOICES = {
    "en": "en-IN-NeerjaNeural", "kn": "kn-IN-SapnaNeural", "hi": "hi-IN-SwaraNeural",
    "mr": "mr-IN-AarohiNeural", "ta": "ta-IN-PallaviNeural", "te": "te-IN-ShrutiNeural",
}


async def _speech(text, voice):
    import edge_tts
    audio = bytearray()
    async for chunk in edge_tts.Communicate(text, voice).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


def _say(text, target):
    """One translated sentence as an mp3 clip. Made once, then reused."""
    text = text[:1000]
    name = hashlib.sha256(f"{target}|{text}".encode()).hexdigest() + ".mp3"
    saved_clip = settings.BASE_DIR / "media" / "voice" / name
    if saved_clip.exists():
        return HttpResponse(saved_clip.read_bytes(), content_type="audio/mpeg")
    try:
        audio = asyncio.run(_speech(text, VOICES[target]))
        if audio:
            saved_clip.parent.mkdir(parents=True, exist_ok=True)
            saved_clip.write_bytes(audio)
        return HttpResponse(audio, content_type="audio/mpeg")
    except Exception as e:
        print(f"[voice] {e}")
        return JsonResponse({"error": str(e)[:200]}, status=503)


def page(request):
    if request.method != "POST":
        return render(request, "core/video.html", {"languages": ALL})

    say = request.POST.get("say", "").strip()
    if say:
        language = request.POST.get("language", "kn")
        if language not in VOICES:
            return JsonResponse({"error": "Unsupported language."}, status=400)
        return _say(say, language)

    video = request.FILES.get("video")
    target = request.POST.get("language", "kn")
    spoken = request.POST.get("spoken", "")
    if not video or target not in ALL:
        return JsonResponse({"error": "Choose a video first."}, status=400)
    if not video.name.lower().endswith(TYPES):
        return JsonResponse({"error": "Use an mp4, webm, mp3, m4a or wav file."}, status=400)
    if video.size > MAX_MB * 1024 * 1024:
        return JsonResponse({"error": f"The file is too big. The limit is {MAX_MB} MB."}, status=400)

    try:
        segments, same = _listen(video, spoken, target)
        if not segments:
            return JsonResponse({"error": "No speech was found in this video."}, status=400)

        texts = [s["text"].strip() for s in segments]
        if not same:
            done = []
            for i in range(0, len(texts), 8):  # small batches so nothing times out
                done += translate_many(texts[i:i + 8], target)
            texts = done

        cues = [{"start": s["start"], "end": s["end"], "text": t}
                for s, t in zip(segments, texts)]

        video.seek(0)  # it was already read once for the speech service
        item = TeacherVideo.objects.create(
            owner=request.user,
            title=video.name[:200], language=target, spoken=spoken,
            cues_json=json.dumps(cues, ensure_ascii=False), file=video,
        )
        return JsonResponse({"id": item.id, "cues": cues, "speech_lang": ALL[target][1]})
    except Exception as e:
        print(f"[video] {e}")
        return JsonResponse({"error": str(e)[:200]}, status=503)

def _mine(request, pk):
    """Everyone opens only their own videos. The admin can open all."""
    videos = TeacherVideo.objects.all()
    if not request.user.is_superuser:
        videos = _mine_or_shared(request, TeacherVideo)
    return get_object_or_404(videos, pk=pk)


def saved(request, pk):
    """Open a video translated earlier (from Past lessons)."""
    item = _mine(request, pk)
    return render(request, "core/video.html", {"languages": ALL, "saved": {
        "title": item.title,
        "language": item.language,
        "spoken": item.spoken,
        "cues": json.loads(item.cues_json),
        "speech_lang": ALL[item.language][1],
        "file": f"/video/{item.id}/file/",
    }})


def saved_file(request, pk):
    item = _mine(request, pk)
    try:
        return FileResponse(item.file.open("rb"))
    except FileNotFoundError:
        raise Http404("The video file is missing from the media folder.")