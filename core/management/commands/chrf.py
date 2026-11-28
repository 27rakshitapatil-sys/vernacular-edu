from collections import defaultdict

from django.core.management.base import BaseCommand
from sacrebleu.metrics import CHRF

from core.models import Lesson


def _join(lesson, machine):
    parts = ([lesson.machine_lesson, lesson.machine_questions, lesson.machine_story]
             if machine else
             [lesson.simplified_text, lesson.questions, lesson.story])
    return "\n".join(p.strip() for p in parts)


class Command(BaseCommand):
    help = "chrF++ between machine output and teacher-reviewed text (higher = fewer edits needed)"

    def handle(self, *args, **opts):
        chrf = CHRF(word_order=2)  # word_order=2 gives chrF++
        lessons = Lesson.objects.filter(status__in=["approved", "edited"]).exclude(machine_lesson="")
        if not lessons.exists():
            self.stdout.write("No reviewed lessons with a stored machine copy yet. "
                              "Generate new lessons, review them, then run this again.")
            return

        groups = defaultdict(lambda: {"hyp": [], "ref": [], "edited": 0, "n": 0})
        for l in lessons:
            for key in (l.language, "ALL"):
                g = groups[key]
                g["hyp"].append(_join(l, True))
                g["ref"].append(_join(l, False))
                g["n"] += 1
                g["edited"] += 1 if l.status == "edited" else 0

        self.stdout.write(f"{'Language':<10}{'Lessons':>8}{'Edited':>8}{'chrF++':>10}")
        for key in sorted(groups, key=lambda k: (k == "ALL", k)):
            g = groups[key]
            score = chrf.corpus_score(g["hyp"], [g["ref"]]).score
            self.stdout.write(f"{key:<10}{g['n']:>8}{g['edited']:>8}{score:>10.1f}")

        edited_only = [l for l in lessons if l.status == "edited"]
        if edited_only:
            hyp = [_join(l, True) for l in edited_only]
            ref = [_join(l, False) for l in edited_only]
            self.stdout.write(f"\nEdited lessons only: chrF++ = "
                              f"{chrf.corpus_score(hyp, [ref]).score:.1f} ({len(edited_only)} lessons)")
        self.stdout.write("\n100 = teachers changed nothing. Lower = more post-editing needed.")