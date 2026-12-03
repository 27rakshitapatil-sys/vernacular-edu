import time
import statistics
from django.core.management.base import BaseCommand
from core.services import pedagogy

SAMPLES = [
    "Plants make their own food using sunlight, water and carbon dioxide. This process is called photosynthesis. It happens in the green leaves of the plant.",
    "The water cycle describes how water moves between the earth and the sky. Water evaporates from rivers and oceans, forms clouds, and falls back as rain.",
    "A triangle has three sides and three angles. The sum of all the angles inside a triangle is always one hundred and eighty degrees.",
]
LANGS = ["kn", "hi", "mr", "ta", "te"]


class Command(BaseCommand):
    help = "Measure end-to-end generation latency per language"

    def handle(self, *args, **opts):
        results = {}
        for lang in LANGS:
            times = []
            for text in SAMPLES:
                start = time.perf_counter()
                try:
                    pedagogy.generate_translated(text, lang, 3)
                    times.append(time.perf_counter() - start)
                except Exception as e:
                    self.stdout.write(f"  {lang} failed: {e}")
            results[lang] = times

        self.stdout.write("\nLang | runs | mean (s) | min (s) | max (s)")
        self.stdout.write("-" * 44)
        allt = []
        for lang, t in results.items():
            if t:
                allt += t
                self.stdout.write(f"{lang:4} | {len(t):4} | {statistics.mean(t):8.1f} | {min(t):7.1f} | {max(t):7.1f}")
        if allt:
            self.stdout.write(f"\nOverall mean: {statistics.mean(allt):.1f} s over {len(allt)} runs")