import csv
from django.core.management.base import BaseCommand
from sacrebleu.metrics import CHRF
from core.services.translate import translate_many


class Command(BaseCommand):
    help = "chrF++ of our English->Kannada translation vs the textbook's own Kannada"

    def handle(self, *args, **opts):
        chrf = CHRF(word_order=2)
        scores = []
        with open("dataset/eval_pairs.csv", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                en, ref = row["english"].strip(), row["kannada"].strip()
                if not en or not ref:
                    continue
                hyp = translate_many([en], "kn")[0]
                s = chrf.sentence_score(hyp, [ref]).score
                scores.append(s)
                self.stdout.write(f"{row['id']}: chrF++ {s:.1f}")
                self.stdout.write(f"  ours: {hyp[:90]}")
                self.stdout.write(f"  book: {ref[:90]}")
        if scores:
            self.stdout.write(f"\nMean chrF++: {sum(scores) / len(scores):.1f} over {len(scores)} passages")