import json
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models


class Lesson(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending review"),
        ("approved", "Approved"),
        ("edited", "Edited by teacher"),
        ("flagged", "Flagged"),
    ]

    # Who made it. Students see only their own.
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE)
    # Students who may also see it
    shared_with = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True,
                                         related_name="shared_lessons")
    title = models.CharField(max_length=200)
    language = models.CharField(max_length=10)
    grade = models.CharField(max_length=20)
    original_text = models.TextField()
    simplified_text = models.TextField()
    questions = models.TextField()
    story = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    # Bilingual primer: English version stored as JSON
    english_json = models.TextField(blank=True, default="")
    # Untouched machine output, kept so we can measure how much teachers edit (chrF++)
    machine_lesson = models.TextField(blank=True, default="")
    machine_questions = models.TextField(blank=True, default="")
    machine_story = models.TextField(blank=True, default="")

    # Teacher review loop
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    teacher_note = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Feedback and measurements (for the evaluation chapter)
    rating = models.IntegerField(null=True, blank=True)
    feedback_comment = models.TextField(blank=True, default="")
    latency_ms = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def english(self):
        try:
            return json.loads(self.english_json) if self.english_json else {}
        except ValueError:
            return {}

    def __str__(self):
        return f"{self.title} ({self.language}, grade {self.grade})"


class GlossaryTerm(models.Model):
    english = models.CharField(max_length=100, unique=True)
    kn = models.CharField("Kannada", max_length=100, blank=True)
    hi = models.CharField("Hindi", max_length=100, blank=True)
    mr = models.CharField("Marathi", max_length=100, blank=True)
    ta = models.CharField("Tamil", max_length=100, blank=True)
    te = models.CharField("Telugu", max_length=100, blank=True)

    def __str__(self):
        return self.english

class Correction(models.Model):
    """A sentence the teacher fixed. Used again instead of machine translation."""
    english = models.TextField()
    language = models.CharField(max_length=10)
    corrected = models.TextField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["english", "language"], name="one_fix_per_sentence"),
        ]

    def __str__(self):
        return f"{self.english[:50]} ({self.language})"

def video_storage():
    """Videos are kept in the project's media folder (not uploaded to GitHub)."""
    return FileSystemStorage(location=settings.BASE_DIR / "media")


class TeacherVideo(models.Model):
    # Who made it. Students see only their own.
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE)
    # Students who may also see it
    shared_with = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True,
                                         related_name="shared_videos")
    title = models.CharField(max_length=200)
    language = models.CharField(max_length=10)  # student's language
    spoken = models.CharField(max_length=10)    # teacher's language
    cues_json = models.TextField()              # translated captions with times
    file = models.FileField(upload_to="videos/", storage=video_storage)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.language})"
class Textbook(models.Model):
    BOARD_CHOICES = [
        ("KA", "Karnataka State Board (KTBS)"),
        ("CBSE", "CBSE (NCERT)"),
    ]
    MEDIUM_CHOICES = [
        ("en", "English"),
        ("kn", "Kannada"),
        ("hi", "Hindi"),
        ("mr", "Marathi"),
        ("ta", "Tamil"),
        ("te", "Telugu"),
    ]
    SUBJECT_CHOICES = [
        ("evs", "EVS / The World Around Us"),
        ("math", "Mathematics"),
        ("eng", "English"),
        ("lang", "Kannada"),
        ("hin", "Hindi"),
        ("art", "Arts"),
        ("pe", "Physical Education"),
    ]

    board = models.CharField(max_length=10, choices=BOARD_CHOICES)
    grade = models.PositiveSmallIntegerField(choices=[(i, f"Class {i}") for i in range(1, 6)])
    subject = models.CharField(max_length=10, choices=SUBJECT_CHOICES)
    medium = models.CharField(max_length=10, choices=MEDIUM_CHOICES, default="en")
    title = models.CharField(max_length=200)
    url = models.URLField(max_length=500, help_text="Official KTBS/NCERT link or direct .pdf URL")
    notes = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["board", "grade", "subject", "medium", "title"]
        constraints = [
            models.UniqueConstraint(
                fields=["board", "grade", "subject", "medium", "title"],
                name="unique_textbook_entry",
            )
        ]

    @property
    def is_direct_pdf(self):
        return self.url.lower().split("?")[0].endswith(".pdf")

    @property
    def ocr_lang(self):
        return {"en": "eng", "kn": "kan", "hi": "hin", "mr": "mar", "ta": "tam", "te": "tel"}.get(self.medium, "eng")

    def __str__(self):
        return f"{self.board} Class {self.grade} - {self.title} ({self.get_medium_display()})"