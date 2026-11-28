import csv

from django.core.management.base import BaseCommand

from core.models import GlossaryTerm

LANGS = ("kn", "hi", "mr", "ta", "te")


class Command(BaseCommand):
    help = "Import glossary terms from a CSV file with columns: english,kn,hi,mr,ta,te"

    def add_arguments(self, parser):
        parser.add_argument("csv_path")

    def handle(self, *args, **opts):
        created = updated = 0
        with open(opts["csv_path"], encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                english = (row.get("english") or "").strip().lower()
                if not english:
                    continue
                # only overwrite languages that have a value in the CSV
                defaults = {c: (row.get(c) or "").strip() for c in LANGS if (row.get(c) or "").strip()}
                _, was_created = GlossaryTerm.objects.update_or_create(english=english, defaults=defaults)
                created += was_created
                updated += not was_created
        self.stdout.write(f"Done: {created} new terms, {updated} updated. Total: {GlossaryTerm.objects.count()}")