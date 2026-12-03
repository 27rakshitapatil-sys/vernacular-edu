import json
import re
from pathlib import Path
import csv

from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.csrf import csrf_exempt

from core.services import translate as translate_service

PDF_DIR = Path(settings.BASE_DIR) / "dataset" / "pdfs"
BOOKS = {"en": "KA_en_c3_evs.pdf", "kn": "KA_kn_c3_evs.pdf"}
_readers = {}


def _reader(medium):
    from pypdf import PdfReader
    if medium not in _readers:
        _readers[medium] = PdfReader(str(PDF_DIR / BOOKS[medium]))
    return _readers[medium]


def index(request):
    return render(request, "core/library.html", {
        "en_pages": len(_reader("en").pages),
        "kn_pages": len(_reader("kn").pages),
    })


@xframe_options_sameorigin
def pdf(request, medium):
    if medium not in BOOKS or not (PDF_DIR / BOOKS[medium]).exists():
        raise Http404("Book not found")
    return FileResponse(open(PDF_DIR / BOOKS[medium], "rb"), content_type="application/pdf")


def text(request, n):
    pages = _reader("en").pages
    if n < 1 or n > len(pages):
        return JsonResponse({"text": "", "error": "Page out of range"})
    return JsonResponse({"text": (pages[n - 1].extract_text() or "").strip()})


def _chunks(src, limit=400):
    """Split text into sentence groups of at most `limit` characters,
    because the free translators reject long inputs."""
    sentences = re.split(r"(?<=[.!?])\s+", src.strip())
    out, cur = [], ""
    for s in sentences:
        if cur and len(cur) + len(s) + 1 > limit:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        out.append(cur)
    return out


@csrf_exempt
def translate_text(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    try:
        data = json.loads(request.body)
        src = (data.get("text") or "").strip()
        target = data.get("target", "kn")
        if target not in ("kn", "hi", "mr", "ta", "te"):
            return JsonResponse({"error": "Unsupported language."}, status=400)
        if not src:
            return JsonResponse({"error": "No text to translate."}, status=400)
        parts = translate_service.translate_many(_chunks(src), target)
        return JsonResponse({"text": " ".join(parts)})
    except Exception as e:
        return JsonResponse({"error": "Translation failed: %s" % e}, status=500)

EVAL_CSV = Path(settings.BASE_DIR) / "dataset" / "eval_pairs.csv"


def _pair_rows():
    if not EVAL_CSV.exists():
        return []
    with open(EVAL_CSV, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@csrf_exempt
def save_pair(request):
    rows = _pair_rows()
    if request.method == "GET":
        return JsonResponse({"count": len(rows)})
    try:
        data = json.loads(request.body)
        en = re.sub(r"\s+", " ", data.get("english") or "").strip()
        kn = re.sub(r"\s+", " ", data.get("kannada") or "").strip()
        if not en or not kn:
            return JsonResponse({"error": "Both English and Kannada are needed."}, status=400)
        ids = [int(r["id"]) for r in rows if (r.get("id") or "").isdigit()]
        new_id = (max(ids) if ids else 0) + 1
        rows.append({"id": new_id, "english": en, "kannada": kn})
        EVAL_CSV.parent.mkdir(exist_ok=True)
        with open(EVAL_CSV, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "english", "kannada"], extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        return JsonResponse({"id": new_id, "count": len(rows)})
    except PermissionError:
        return JsonResponse({"error": "Close eval_pairs.csv in Excel/Notepad first."}, status=500)
    except Exception as e:
        return JsonResponse({"error": "Could not save: %s" % e}, status=500)