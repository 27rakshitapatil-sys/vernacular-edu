from django.contrib import admin
from django.urls import path
from core import pwa
from core import views
from core import exports

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('history/', views.history, name='history'),
    path('part/', views.part, name='part'),
    path('save/', views.save, name='save'),
    path('review/<int:pk>/', views.review, name='review'),
    path('english/', views.english, name='english'),
    path('evaluation/', views.evaluation, name='evaluation'),
    path("manifest.json", pwa.manifest),
    path("sw.js", pwa.service_worker),
     path("export.csv", exports.export_csv),
]