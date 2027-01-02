
import csv
import io
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from django.conf import settings
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from pypdf import PdfReader

from core.models import Textbook
from core.services import translate as translate_service


PDF_DIR = Path(settings.BASE_DIR) / "dataset" / "pdfs"

BOOKS = {
    "en": "KA_en_c3_evs.pdf",
    "kn": "KA_kn_c3_evs.pdf",
}

# Local PDFs matched to textbook records.
LOCAL_BOOKS = {
    ("KA", 3, "evs", "en"): "KA_en_c3_evs.pdf",
    ("KA", 3, "evs", "kn"): "KA_kn_c3_evs.pdf",
}

_readers = {}

ALLOWED_PDF_HOSTS = {
    "ncert.nic.in",
    "www.ncert.nic.in",
    "textbooks.karnataka.gov.in",
    "ktbs.kar.nic.in",
    "cdn1.byjus.com",
}

MAX_REMOTE_PDF_MB = 30
_remote_cache = {}


def _local_pdf_for_book(book):
    """Return local PDF path when available."""
    key = (book.board, book.grade, book.subject, book.medium)
    filename = LOCAL_BOOKS.get(key)

    if not filename:
        return None

    path = PDF_DIR / filename
    return path if path.is_file() else None


def _reader(medium):
    if medium not in _readers:
        filename = BOOKS.get(medium)

        if not filename:
            raise Http404("Book not found")

        path = PDF_DIR / filename

        if not path.is_file():
            raise Http404("Book not found")

        _readers[medium] = PdfReader(str(path))

    return _readers[medium]


def index(request):
    books = Textbook.objects.all()

    board = request.GET.get("board", "")
    grade = request.GET.get("grade", "")
    medium = request.GET.get("medium", "")
    subject = request.GET.get("subject", "")

    if board in ("KA", "CBSE"):
        books = books.filter(board=board)

    if grade.isdigit() and 1 <= int(grade) <= 5:
        books = books.filter(grade=int(grade))

    if medium in dict(Textbook.MEDIUM_CHOICES):
        books = books.filter(medium=medium)

    if subject in dict(Textbook.SUBJECT_CHOICES):
        books = books.filter(subject=subject)

    return render(request, "core/library.html", {
        "books": books,
        "board_choices": Textbook.BOARD_CHOICES,
        "medium_choices": Textbook.MEDIUM_CHOICES,
        "subject_choices": Textbook.SUBJECT_CHOICES,
        "grades": [1, 2, 3, 4, 5],
        "filters": {
            "board": board,
            "grade": grade,
            "medium": medium,
            "subject": subject,
        },
    })


@xframe_options_sameorigin
def open_book(request, pk):
    """
    Open local PDFs first.
    For other textbooks, open their individual saved URL.
    """
    book = get_object_or_404(Textbook, pk=pk)

    local_path = _local_pdf_for_book(book)

    if local_path:
        return FileResponse(
            open(local_path, "rb"),
            content_type="application/pdf"
        )

    # Open the individual textbook URL saved in the database.
    if not book.url:
        raise Http404("Textbook URL is not available.")

    return JsonRedirect(book.url)


def JsonRedirect(url):
    """
    Redirect to the textbook's saved URL.
    """
    from django.http import HttpResponseRedirect
    return HttpResponseRedirect(url)


@require_POST
def translate_link_page(request):
    book = get_object_or_404(
        Textbook,
        pk=request.POST.get("book_id")
    )

    page_raw = request.POST.get("page", "1")
    target = request.POST.get("target", "kn")

    if target not in ("kn", "hi", "mr", "ta", "te"):
        return JsonResponse(
            {"error": "Unsupported language."},
            status=400
        )

    if not page_raw.isdigit() or int(page_raw) < 1:
        return JsonResponse(
            {"error": "Enter a valid page number (1 or higher)."},
            status=400
        )

    page_num = int(page_raw)

    try:
        local_path = _local_pdf_for_book(book)

        if local_path:
            reader = PdfReader(str(local_path))

        else:
            url = book.url.strip()
            parsed = urlparse(url)

            if (
                parsed.scheme != "https"
                or parsed.hostname not in ALLOWED_PDF_HOSTS
            ):
                return JsonResponse({
                    "error": (
                        "This textbook does not have a local PDF or an "
                        "allowed direct PDF link. Open the book and use "
                        "the screenshot reading option."
                    )
                }, status=400)

            pdf_bytes = _remote_cache.get(url)

            if pdf_bytes is None:
                with requests.get(
                    url,
                    timeout=30,
                    stream=True
                ) as response:

                    response.raise_for_status()

                    final = urlparse(response.url)

                    if (
                        final.scheme != "https"
                        or final.hostname not in ALLOWED_PDF_HOSTS
                    ):
                        return JsonResponse(
                            {"error": "Redirected to an untrusted host."},
                            status=400
                        )

                    content_type = response.headers.get(
                        "Content-Type", ""
                    ).lower()

                    if (
                        "pdf" not in content_type
                        and not book.is_direct_pdf
                    ):
                        return JsonResponse({
                            "error": (
                                "This link opens a webpage instead of a "
                                "direct PDF. Open the book and use the "
                                "screenshot reading option."
                            )
                        }, status=400)

                    buffer = io.BytesIO()
                    limit = MAX_REMOTE_PDF_MB * 1024 * 1024

                    for chunk in response.iter_content(
                        chunk_size=65536
                    ):
                        if not chunk:
                            continue

                        buffer.write(chunk)

                        if buffer.tell() > limit:
                            return JsonResponse({
                                "error": (
                                    f"PDF is larger than "
                                    f"{MAX_REMOTE_PDF_MB} MB."
                                )
                            }, status=400)

                    pdf_bytes = buffer.getvalue()

                if len(_remote_cache) >= 5:
                    _remote_cache.clear()

                _remote_cache[url] = pdf_bytes

            reader = PdfReader(io.BytesIO(pdf_bytes))

        if page_num > len(reader.pages):
            return JsonResponse({
                "error": (
                    f"This PDF only has {len(reader.pages)} pages."
                )
            }, status=400)

        text = (
            reader.pages[page_num - 1].extract_text() or ""
        ).strip()

        if not text:
            return JsonResponse({
                "error": (
                    "No selectable text found on this page. "
                    "It may be a scanned image. Take a screenshot "
                    "and use 'Read from screenshot' below."
                )
            }, status=400)

        translated_parts = translate_service.translate_many(
            _chunks(text),
            target
        )

        translated = " ".join(translated_parts)

        return JsonResponse({
            "pages": len(reader.pages),
            "original": text,
            "translated": translated,
        })

    except requests.exceptions.SSLError:
        return JsonResponse({
            "error": (
                "The remote PDF has an SSL certificate problem. "
                "Try again later or use the screenshot reading option. "
                "Local PDFs do not require this download."
            )
        }, status=502)

    except Exception as e:
        return JsonResponse({
            "error": f"Could not read textbook: {e}"
        }, status=500)


@xframe_options_sameorigin
def pdf(request, medium):
    if medium not in BOOKS:
        raise Http404("Book not found")

    path = PDF_DIR / BOOKS[medium]

    if not path.is_file():
        raise Http404("Book not found")

    return FileResponse(
        open(path, "rb"),
        content_type="application/pdf"
    )


def text(request, n):
    pages = _reader("en").pages

    if n < 1 or n > len(pages):
        return JsonResponse({
            "text": "",
            "error": "Page out of range"
        })

    return JsonResponse({
        "text": (pages[n - 1].extract_text() or "").strip()
    })


def _chunks(src, limit=400):
    """Split text into sentence groups for translation."""
    sentences = re.split(r"(?<=[.!?])\s+", src.strip())

    output = []
    current = ""

    for sentence in sentences:
        if current and len(current) + len(sentence) + 1 > limit:
            output.append(current)
            current = sentence
        else:
            current = (current + " " + sentence).strip()

    if current:
        output.append(current)

    return output


@csrf_exempt
def translate_text(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "POST only"},
            status=405
        )

    try:
        data = json.loads(request.body)

        source = (data.get("text") or "").strip()
        target = data.get("target", "kn")

        if target not in ("kn", "hi", "mr", "ta", "te"):
            return JsonResponse(
                {"error": "Unsupported language."},
                status=400
            )

        if not source:
            return JsonResponse(
                {"error": "No text to translate."},
                status=400
            )

        parts = translate_service.translate_many(
            _chunks(source),
            target
        )

        return JsonResponse({
            "text": " ".join(parts)
        })

    except Exception as e:
        return JsonResponse({
            "error": "Translation failed: %s" % e
        }, status=500)


EVAL_CSV = Path(settings.BASE_DIR) / "dataset" / "eval_pairs.csv"


def _pair_rows():
    if not EVAL_CSV.exists():
        return []

    with open(
        EVAL_CSV,
        encoding="utf-8-sig",
        newline=""
    ) as file:
        return list(csv.DictReader(file))


@csrf_exempt
def save_pair(request):
    rows = _pair_rows()

    if request.method == "GET":
        return JsonResponse({"count": len(rows)})

    try:
        data = json.loads(request.body)

        english = re.sub(
            r"\s+",
            " ",
            data.get("english") or ""
        ).strip()

        kannada = re.sub(
            r"\s+",
            " ",
            data.get("kannada") or ""
        ).strip()

        if not english or not kannada:
            return JsonResponse({
                "error": "Both English and Kannada are needed."
            }, status=400)

        ids = [
            int(row["id"])
            for row in rows
            if (row.get("id") or "").isdigit()
        ]

        new_id = (max(ids) if ids else 0) + 1

        rows.append({
            "id": new_id,
            "english": english,
            "kannada": kannada
        })

        EVAL_CSV.parent.mkdir(exist_ok=True)

        with open(
            EVAL_CSV,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["id", "english", "kannada"],
                extrasaction="ignore"
            )

            writer.writeheader()
            writer.writerows(rows)

        return JsonResponse({
            "id": new_id,
            "count": len(rows)
        })

    except PermissionError:
        return JsonResponse({
            "error": (
                "Close eval_pairs.csv in Excel/Notepad first."
            )
        }, status=500)

    except Exception as e:
        return JsonResponse({
            "error": "Could not save: %s" % e
        }, status=500)
