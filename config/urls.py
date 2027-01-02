from core import live
from django.contrib import admin
from django.urls import path
from core import pwa
from core import views
from core import exports
from core import wertest
from core import library
from core import student
from core import worksheet
from core import search
from core import video
from core import accounts
from core import quiz

urlpatterns = [
    path('search/', search.page),
    path('video/', video.page),
    path('video/<int:pk>/', video.saved),
    path('video/<int:pk>/file/', video.saved_file),
    path('live/', live.page),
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
    path("wer/", wertest.page),
    path("library/", library.index),
    path("library/pdf/<str:medium>/", library.pdf),
    path("library/text/<int:n>/", library.text),
    path("library/translate/", library.translate_text),
    path("library/save_pair/", library.save_pair),
    path("student/", student.home),
    path("student/<int:pk>/", student.lesson),
    path("worksheet/<int:pk>/", worksheet.page),
    path("library/", library.index),
    path("library/link/translate/", library.translate_link_page),
    path("library/book/<int:pk>/", library.open_book),
    path('login/', accounts.login_page),
    path('signup/', accounts.signup_page),
    path('logout/', accounts.logout_page),
    path("student/<int:pk>/quiz/", quiz.quiz),
    ]