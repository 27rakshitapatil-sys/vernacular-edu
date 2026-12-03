from collections import defaultdict
from django.core.management.base import BaseCommand
from core.models import Lesson


def avg(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def fmt(v, nd=1):
    return "-" if v is None else f"{v:.{nd}f}"


class Command(BaseCommand):
    help = "Summary of pilot data: ratings, review status, latency, edit score"

    def add_arguments(self, parser):
        parser.add_argument("--since", help="only count lessons created on/after YYYY-MM-DD")

    def handle(self, *args, **opts):
        lessons = Lesson.objects.all()
        if opts.get("since"):
            lessons = lessons.filter(created_at__date__gte=opts["since"])
        lessons = list(lessons)

        if not lessons:
            self.stdout.write("No lessons found for this period.")
            return

        # Overall counts
        self.stdout.write(f"Total lessons: {len(lessons)}")
        status = defaultdict(int)
        for l in lessons:
            status[l.status] += 1
        self.stdout.write("Review status: " + ", ".join(f"{k}={v}" for k, v in status.items()))
        rated = [l.rating for l in lessons if l.rating]
        self.stdout.write(f"Rated lessons: {len(rated)}, average rating: {fmt(avg(rated), 2)} / 5")
        lat = [l.latency_ms / 1000 for l in lessons if l.latency_ms]
        self.stdout.write(f"Average generation time: {fmt(avg(lat))} s")

        # Per language
        self.stdout.write("\nLang | lessons | avg rating | avg time (s) | approved | edited | flagged")
        self.stdout.write("-" * 70)
        by_lang = defaultdict(list)
        for l in lessons:
            by_lang[l.language].append(l)
        for lang, items in sorted(by_lang.items()):
            r = avg([l.rating for l in items if l.rating])
            t = avg([l.latency_ms / 1000 for l in items if l.latency_ms])
            ap = sum(1 for l in items if l.status == "approved")
            ed = sum(1 for l in items if l.status == "edited")
            fl = sum(1 for l in items if l.status == "flagged")
            self.stdout.write(
                f"{lang:4} | {len(items):7} | {fmt(r, 2):>10} | {fmt(t):>12} | {ap:8} | {ed:6} | {fl:7}"
            )

        # chrF++ between machine output and teacher-edited text
        try:
            from sacrebleu.metrics import CHRF
            chrf = CHRF(word_order=2)
            scores = []
            for l in lessons:
                if l.status == "edited":
                    for machine, final in ((l.machine_lesson, l.simplified_text),
                                           (l.machine_story, l.story)):
                        if machine.strip() and final.strip():
                            scores.append(chrf.sentence_score(final, [machine]).score)
            if scores:
                self.stdout.write(
                    f"\nchrF++ (machine vs teacher-edited): {sum(scores) / len(scores):.1f} over {len(scores)} texts"
                )
        except ImportError:
            pass

        # Teacher comments
        self.stdout.write("\nTeacher comments:")
        found = False
        for l in lessons:
            for label, text in (("feedback", l.feedback_comment), ("note", l.teacher_note)):
                if text.strip():
                    found = True
                    self.stdout.write(f"- [{l.language}, {l.status}, {label}] {text.strip()}")
        if not found:
            self.stdout.write("(none yet)")