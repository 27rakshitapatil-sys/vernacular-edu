"""Remember teacher fixes and reuse them."""
import re

from core.models import Correction


def _key(text):
    """Same sentence, ignoring capitals, extra spaces and the final full stop."""
    return " ".join(text.split()).lower().rstrip(".!।").strip()


def _sentences(text):
    return [s for s in re.split(r"(?<=[.!?।])\s+", text.strip()) if s]


def _store(english, corrected, language):
    Correction.objects.update_or_create(
        english=_key(english), language=language,
        defaults={"corrected": corrected.strip()},
    )


def learn(english, old, new, language):
    """Save only what the teacher changed, sentence by sentence when they line up."""
    if not english.strip() or not new.strip() or old.strip() == new.strip():
        return
    en, before, after = _sentences(english), _sentences(old), _sentences(new)
    if len(en) != len(after):
        _store(english, new, language)  # cannot match sentences, keep the whole text
        return
    for i, (e, a) in enumerate(zip(en, after)):
        if len(before) != len(after) or before[i] != a:
            _store(e, a, language)


def translate_with_memory(texts, target, translate_new):
    """Use saved fixes first; send only the rest to translate_new()."""
    saved = dict(Correction.objects.filter(language=target)
                 .values_list("english", "corrected"))
    plans, todo = [], []
    for text in texts:
        if _key(text) in saved:
            plans.append([saved[_key(text)]])
            continue
        parts = _sentences(text)
        if not any(_key(s) in saved for s in parts):
            parts = [text]
        plan = []
        for s in parts:
            if _key(s) in saved:
                plan.append(saved[_key(s)])
            else:
                plan.append(len(todo))  # filled in after translating
                todo.append(s)
        plans.append(plan)

    done = translate_new(todo, target) if todo else []
    if len(todo) < sum(len(p) for p in plans):
        print(f"[translate] used teacher fixes ({target})")
    return [" ".join(done[x] if isinstance(x, int) else x for x in p) for p in plans]