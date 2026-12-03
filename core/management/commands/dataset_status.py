from pathlib import Path
from django.core.management.base import BaseCommand

STATE = "KA"
CLASSES = [1, 2, 3, 4, 5]
PARALLEL = ["evs", "math"]            # exist in both mediums
SINGLE = {"kn": ["lang"], "en": ["eng"]}


class Command(BaseCommand):
    help = "Show which Karnataka PDFs are present or missing in dataset/pdfs"

    def handle(self, *args, **opts):
        have = {p.stem for p in Path("dataset/pdfs").glob("*.pdf")}
        expected = []
        for c in CLASSES:
            for s in PARALLEL:
                expected += [f"{STATE}_kn_c{c}_{s}", f"{STATE}_en_c{c}_{s}"]
            for med, subs in SINGLE.items():
                expected += [f"{STATE}_{med}_c{c}_{s}" for s in subs]
        missing = [e for e in expected if e not in have]
        self.stdout.write(f"Present: {len(expected) - len(missing)} / {len(expected)}")
        self.stdout.write("Missing:")
        for m in missing:
            self.stdout.write(f"  {m}.pdf")
        extra = sorted(have - set(expected))
        if extra:
            self.stdout.write("Other files (fine, e.g. part 1/2 books): " + ", ".join(extra))