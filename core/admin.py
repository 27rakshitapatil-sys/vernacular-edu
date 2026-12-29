from django.contrib import admin
from .models import Lesson, GlossaryTerm, Correction

admin.site.register(Lesson)
admin.site.register(GlossaryTerm)
admin.site.register(Correction)