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