from django.contrib import admin
from .models import Lesson, GlossaryTerm, Correction, TeacherVideo

admin.site.register(Lesson)
admin.site.register(GlossaryTerm)
admin.site.register(Correction)
admin.site.register(TeacherVideo)