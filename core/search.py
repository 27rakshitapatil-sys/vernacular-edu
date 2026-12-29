"""Textbook search: find the textbook passages closest to a topic (FAISS)."""
import re

from django.http import JsonResponse
from django.shortcuts import render

from . import library
from .services.translate import to_english

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_cache = {}

# "LESSON - 4" as printed at the start of each lesson (capital letters only)
HEADING = re.compile(r"\bL\s?E\s?S\s?S\s?O\s?N\s*[-–—:.]?\s*(\d{1,2})\b")
# what a teacher may type: "lesson 2", "2nd lesson", "2", "ಪಾಠ 2"
ASKED = re.compile(r"(?:lesson|chapter|ಪಾಠ)\D{0,4}(\d{1,2})|(\d{1,2})\s*(?:st|nd|rd|th)?\s*(?:lesson|chapter)|^\s*(\d{1,2})\s*$", re.I)


def _clean(text):
    """Remove the repeated page footer, page numbers and the 'you will learn' list."""
    text = re.sub(r"©\s*KTBS|Not to be republished", " ", text or "", flags=re.I)
    text = re.sub(r"^\s*\d{1,3}\s*$", " ", text, flags=re.M)
    text = " ".join(text.split())
    text = re.sub(r"^\d{1,3}\s+(?=\D)", "", text)  # page number at the top
    return _drop_objectives(text)


def _drop_objectives(text):
    """Cut from 'After studying this lesson' to the end of the last bullet in that list."""
    start = re.search(r"After\s+(studying|learning|reading|completing)\s+this\s+(lesson|unit|chapter)",
                      text, re.I)
    if not start:
        return text
    last = None
    for bullet in re.finditer(r"[•●▪◦\uf0b7]", text[start.end():]):
        position = start.end() + bullet.start()
        if position - (last or start.end()) > 300:
            break  # a later bullet that belongs to the lesson itself
        last = position
    if last is None:
        return text
    stop = re.compile(r"[.?!](\s|$)").search(text, last)
    if not stop:
        return text[:start.start()].strip()
    return f"{text[:start.start()]} {text[stop.end():]}".strip()


def _lessons():
    """Find where every lesson starts and ends: {number: (first page, last page, text)}."""
    if "lessons" in _cache:
        return _cache["lessons"]
    pages = [_clean(p.extract_text()) for p in library._reader("en").pages]
    raw = [p.extract_text() or "" for p in library._reader("en").pages]

    starts = []  # (page index, lesson number)
    for i, page_text in enumerate(raw):
        found = HEADING.findall(page_text)
        if len(found) == 1:  # several on one page means a contents page
            starts.append((i, int(found[0])))

    lessons = {}
    for i, number in starts:
        if number in lessons:
            continue  # heading repeated on later pages
        later = [j for j, n in starts if j > i and n != number]
        end = min(later[0] if later else len(pages), i + 15)
        parts = pages[i:end]
        cut = HEADING.search(parts[0])
        if cut:
            parts[0] = parts[0][cut.start():]
        body = "\n\n".join(p for p in parts if p)
        body = re.sub(r"\s*([•●▪◦\uf0b7])", r"\n\1", body)
        lessons[number] = (i + 1, end, body)
    _cache["lessons"] = lessons
    return lessons


def whole_lesson(number):
    lessons = _lessons()
    if number not in lessons:
        have = ", ".join(str(n) for n in sorted(lessons)) or "none"
        raise LookupError(f"Lesson {number} not found. Lessons found in the book: {have}.")
    first, last, body = lessons[number]
    return [{"title": f"Lesson {number} (PDF pages {first}-{last}, source: KTBS)",
             "page": first, "text": body}]


def _passages():
    """Cut every English textbook page into pieces of about 600 characters."""
    out = []
    for number, page in enumerate(library._reader("en").pages, start=1):
        words = _clean(page.extract_text()).split()
        piece = ""
        for word in words:
            piece = f"{piece} {word}".strip()
            if len(piece) >= 600:
                out.append((number, piece))
                piece = ""
        if len(piece) >= 80:  # ignore page numbers and tiny scraps
            out.append((number, piece))
    return out


def _embed(texts):
    if "model" not in _cache:
        from sentence_transformers import SentenceTransformer
        _cache["model"] = SentenceTransformer(MODEL_NAME)
    return _cache["model"].encode(texts, normalize_embeddings=True).astype("float32")


def _index():
    """Built once, on the first search after the server starts."""
    if "index" not in _cache:
        import faiss
        passages = _passages()
        if not passages:
            raise RuntimeError("No text found in the textbook PDF.")
        vectors = _embed([text for _, text in passages])
        index = faiss.IndexFlatIP(vectors.shape[1])  # cosine similarity
        index.add(vectors)
        _cache["index"] = (index, passages)
        print(f"[search] indexed {len(passages)} passages")
    return _cache["index"]


def find(topic, k=3):
    index, passages = _index()
    scores, ids = index.search(_embed([topic]), min(k, len(passages)))
    return [{"page": passages[i][0], "text": passages[i][1], "score": round(float(s), 2)}
            for s, i in zip(scores[0], ids[0])]


def page(request):
    if request.method == "POST":
        topic = request.POST.get("topic", "").strip()
        if not topic:
            return JsonResponse({"error": "Type a topic first."}, status=400)
        try:
            asked = ASKED.search(topic)
            if asked:
                number = int(next(g for g in asked.groups() if g))
                return JsonResponse({"results": whole_lesson(number)})
            return JsonResponse({"results": find(to_english(topic))})
        except LookupError as e:
            return JsonResponse({"error": str(e)}, status=404)
        except Exception as e:
            print(f"[search] {e}")
            return JsonResponse({"error": f"Search failed: {e}"}, status=500)
    return render(request, "core/search.html")