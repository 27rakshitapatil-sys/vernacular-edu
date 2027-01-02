from django.contrib import admin
from .models import Lesson, GlossaryTerm, Correction, TeacherVideo, Textbook

admin.site.register(Lesson)
admin.site.register(GlossaryTerm)
admin.site.register(Correction)
admin.site.register(TeacherVideo)


@admin.register(Textbook)
class TextbookAdmin(admin.ModelAdmin):
    list_display = ("title", "board", "grade", "subject", "medium", "url")
    list_filter = ("board", "grade", "subject", "medium")
    search_fields = ("title", "url", "notes")