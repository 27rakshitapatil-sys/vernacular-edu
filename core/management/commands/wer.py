import csv
from django.core.management.base import BaseCommand


def wer(ref, hyp):
    r, h = ref.lower().split(), hyp.lower().split()
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(len(r), 1)


class Command(BaseCommand):
    help = "Word error rate from wer_samples.csv (columns: language,reference,heard)"

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?", default="wer_samples.csv")

    def handle(self, *args, **opts):
        by_lang = {}
        with open(opts["path"], encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if not (row.get("heard") or "").strip():
                    continue
                score = wer(row["reference"], row["heard"])
                by_lang.setdefault(row["language"], []).append(score)
        allv = []
        self.stdout.write("Lang | sentences | WER %")
        for lang, v in by_lang.items():
            allv += v
            self.stdout.write(f"{lang:4} | {len(v):9} | {100 * sum(v) / len(v):5.1f}")
        if allv:
            self.stdout.write(f"Overall WER: {100 * sum(allv) / len(allv):.1f}% over {len(allv)} sentences")