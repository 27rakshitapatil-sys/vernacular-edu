"""Textbook search: find the textbook passages closest to a topic (FAISS)."""
from django.http import JsonResponse
from django.shortcuts import render

from . import library
from .services.translate import to_english

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_cache = {}


def _passages():
    """Cut every English textbook page into pieces of about 600 characters."""
    out = []
    for number, page in enumerate(library._reader("en").pages, start=1):
        words = (page.extract_text() or "").split()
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
            return JsonResponse({"results": find(to_english(topic))})
        except Exception as e:
            print(f"[search] {e}")
            return JsonResponse({"error": f"Search failed: {e}"}, status=500)
    return render(request, "core/search.html")