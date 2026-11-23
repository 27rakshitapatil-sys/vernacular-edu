from django.contrib import admin
from django.urls import path
from core.views import index, history, part, save

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", index),
    path("history/", history),
    path("part/", part),
        path("save/", save),
]