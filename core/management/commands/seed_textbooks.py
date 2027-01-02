from django.core.management.base import BaseCommand
from core.models import Textbook

KTBS_PORTAL = "https://textbooks.karnataka.gov.in/en"
NCERT_PORTAL = "https://ncert.nic.in/textbook.php"

ENTRIES = [
    # ---- Karnataka State Board (Classes 1-5) — Direct full-book PDFs ----
    ("KA", 1, "evs", "en", "Environmental Studies (Class 1)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-1-EVS-Textbook-English.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 1, "math", "en", "Mathematics (Class 1)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-1-Maths-Textbook-English.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 1, "eng", "en", "English Reader (Class 1)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-1-English-Textbook.pdf",
     "Direct full PDF (KTBS syllabus)"),

    ("KA", 2, "evs", "en", "Environmental Studies (Class 2)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-2-EVS-Textbook-English.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 2, "math", "en", "Mathematics (Class 2)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-2-Maths-Textbook-English.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 2, "eng", "en", "English Reader (Class 2)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-2-English-Textbook.pdf",
     "Direct full PDF (KTBS syllabus)"),

    ("KA", 3, "evs", "en", "Environmental Studies (Class 3)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-3-EVS-Textbook-English.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 3, "math", "en", "Mathematics Part 1 (Class 3)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-3-Maths-1-Textbook-English.pdf",
     "Direct full PDF (Part 1)"),
    ("KA", 3, "eng", "en", "English Reader (Class 3)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-3-English-Textbook.pdf",
     "Direct full PDF (1st Language)"),
    ("KA", 3, "eng", "en", "English Activity-cum-Reader (Class 3)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-3-English-Activity-cum-Reader.pdf",
     "Direct full PDF"),

    ("KA", 4, "evs", "en", "Environmental Studies (Class 4)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-4-EVS-English-Medium.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 4, "math", "en", "Mathematics Part 1 (Class 4)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-4-Maths-Paper-1-English-Medium.pdf",
     "Direct full PDF (Part 1)"),
    ("KA", 4, "eng", "en", "English Reader (Class 4)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-4-English-Textbook.pdf",
     "Direct full PDF"),
    ("KA", 4, "eng", "en", "English Activity-cum-Reader (Class 4)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-4-English-Activity-cum-Reader.pdf",
     "Direct full PDF"),

    ("KA", 5, "evs", "en", "Environmental Studies (Class 5)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-5-EVS-Textbook-English-Medium.pdf",
     "Direct full PDF (KTBS syllabus)"),
    ("KA", 5, "math", "en", "Mathematics Part 2 (Class 5)",
     "https://cdn1.byjus.com/wp-content/uploads/2019/08/Karnataka-Board-Class-5-maths-2-English-medium.pdf",
     "Direct full PDF (Part 2)"),
    ("KA", 5, "eng", "en", "English First Language (Class 5)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-5-English-Textbook-First-Langauge.pdf",
     "Direct full PDF"),
    ("KA", 5, "eng", "en", "English Second Language (Class 5)",
     "https://cdn1.byjus.com/wp-content/uploads/2020/06/KSEEB-Class-5-English-Textbook-Second-Langauge.pdf",
     "Direct full PDF"),

    # ---- CBSE / NCERT (Classes 1-5) — Direct official NCERT PDFs ----
    ("CBSE", 1, "eng", "en", "Mridang (Class 1)",
     "https://ncert.nic.in/textbook/pdf/aemr1ps.pdf",
     "Official NCERT direct PDF (Prelims)"),
    ("CBSE", 1, "math", "en", "Joyful Mathematics (Class 1)",
     "https://ncert.nic.in/textbook/pdf/aejm101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 1, "hin", "hi", "सारंगी / Sarangi (Class 1)",
     "https://ncert.nic.in/textbook/pdf/ahsr101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),

    ("CBSE", 2, "eng", "en", "Mridang (Class 2)",
     "https://ncert.nic.in/textbook/pdf/bemr101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 2, "hin", "hi", "सारंगी / Sarangi (Class 2)",
     "https://ncert.nic.in/textbook/pdf/bhsr101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),

    ("CBSE", 3, "eng", "en", "Santoor (Class 3)",
     "https://ncert.nic.in/textbook/pdf/cesa101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 3, "math", "en", "Maths Mela (Class 3)",
     "https://ncert.nic.in/textbook/pdf/cemm101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 3, "evs", "en", "Our Wondrous World (Class 3)",
     "https://ncert.nic.in/textbook/pdf/ceev101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 3, "hin", "hi", "वीणा / Veena (Class 3)",
     "https://ncert.nic.in/textbook/pdf/chve101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),

    ("CBSE", 4, "eng", "en", "Santoor (Class 4)",
     "https://ncert.nic.in/textbook/pdf/desa101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 4, "math", "en", "Maths Mela (Class 4)",
     "https://ncert.nic.in/textbook/pdf/demm101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 4, "evs", "en", "Our Wondrous World (Class 4)",
     "https://ncert.nic.in/textbook/pdf/deev101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 4, "hin", "hi", "वीणा / Veena (Class 4)",
     "https://ncert.nic.in/textbook/pdf/dhve101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),

    ("CBSE", 5, "eng", "en", "Santoor (Class 5)",
     "https://ncert.nic.in/textbook/pdf/eesa101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 5, "math", "en", "Maths Mela (Class 5)",
     "https://ncert.nic.in/textbook/pdf/eemm101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 5, "evs", "en", "Our Wondrous World (Class 5)",
     "https://ncert.nic.in/textbook/pdf/eeev101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
    ("CBSE", 5, "hin", "hi", "वीणा / Veena (Class 5)",
     "https://ncert.nic.in/textbook/pdf/ehve101.pdf",
     "Official NCERT direct PDF (Chapter 1)"),
]


class Command(BaseCommand):
    help = "Seed Class 1-5 Karnataka (KTBS) and CBSE (NCERT) direct PDF textbook links"

    def handle(self, *args, **opts):
        created = 0
        updated = 0
        for board, grade, subject, medium, title, url, notes in ENTRIES:
            _, was_created = Textbook.objects.update_or_create(
                board=board,
                grade=grade,
                subject=subject,
                medium=medium,
                title=title,
                defaults={"url": url, "notes": notes},
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Done! Created {created}, updated {updated} direct PDF links (total: {Textbook.objects.count()})."
        ))