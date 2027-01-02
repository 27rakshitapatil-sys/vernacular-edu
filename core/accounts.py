"""Login for teachers and students.

Teacher = a user with "Staff status". Students sign up themselves.
Teachers sign up with the school code (TEACHER_CODE in .env).
"""
import os

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.middleware.csrf import get_token
from django.shortcuts import redirect, render
from django.utils.cache import add_never_cache_headers
from django.utils.html import escape
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

# Pages anyone can open without logging in
PUBLIC = ("/login/", "/signup/", "/admin/", "/static/", "/manifest.json", "/sw.js")
# Pages a student can open. Everything else is for teachers only.
STUDENT = ("/student/", "/worksheet/", "/live/", "/video/", "/library/", "/search/", "/logout/")
TEACHER_ONLY = ("/library/save_pair/",)
# Making a lesson (exact addresses)
MAKE_LESSON = ("/", "/part/", "/english/", "/save/")


def _home(user):
    return "/" if user.is_staff else "/student/"


def _next(request, user):
    url = request.POST.get("next", "")
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return url
    return _home(user)


def login_page(request):
    role = request.POST.get("role") or request.GET.get("role") or "student"
    error = ""
    if request.method == "POST":
        user = authenticate(request,
                            username=request.POST.get("username", "").strip(),
                            password=request.POST.get("password", ""))
        if user is None:
            error = "Wrong username or password."
        elif role == "teacher" and not user.is_staff:
            error = "This is not a teacher account. Choose Student."
        else:
            login(request, user)
            return redirect(_next(request, user))
    return render(request, "core/login.html", {
        "role": role, "error": error,
        "next": request.POST.get("next") or request.GET.get("next", ""),
    })


def signup_page(request):
    """Students sign up freely. Teachers also need the school code."""
    teacher = (request.POST.get("role") or request.GET.get("role")) == "teacher"
    form = UserCreationForm(request.POST or None)
    code_error = ""
    if request.method == "POST":
        if teacher:
            real = os.environ.get("TEACHER_CODE", "").strip()
            if not real:
                code_error = "Teacher sign up is closed. Ask the admin."
            elif request.POST.get("code", "").strip() != real:
                code_error = "Wrong school code."
        if form.is_valid() and not code_error:
            user = form.save(commit=False)
            user.is_staff = teacher
            user.save()
            login(request, user)
            return redirect(_home(user))
    return render(request, "core/login.html", {
        "signup": True, "teacher": teacher, "form": form, "code_error": code_error,
    })


@require_POST
def logout_page(request):
    logout(request)
    return redirect("/login/")


class LoginRequiredByRole:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self._check(request)
        add_never_cache_headers(response)  # Back must not show pages after logout
        if not request.path_info.startswith("/admin/"):
            self._add_back(response)
        return response

    def _check(self, request):
        path = request.path_info
        if path.startswith(PUBLIC):
            return self.get_response(request)

        user = request.user
        if not user.is_authenticated:
            return redirect(f"/login/?next={path}")
        if not user.is_staff and (path.startswith(TEACHER_ONLY)
                                  or not (path.startswith(STUDENT) or path in MAKE_LESSON)):
            return redirect("/student/")

        response = self.get_response(request)
        return self._add_logout(request, response)

    def _add_logout(self, request, response):
        """Put the user name and a Logout button in the top bar."""
        marker = b'<div class="vv-links">'
        if response.streaming or "text/html" not in response.get("Content-Type", ""):
            return response
        if marker not in response.content:
            return response
        button = (
            '<form method="post" action="/logout/" style="margin:0">'
            f'<input type="hidden" name="csrfmiddlewaretoken" value="{get_token(request)}">'
            '<button type="submit" style="width:auto;margin:0;padding:5px 14px;border:2px solid #c0392b;'
            'background:#fff;color:#c0392b;font-size:14px;font-weight:800;cursor:pointer">Logout</button>'
            '</form>'
        )
        # show who is logged in, before the Logout button
        role = "Teacher" if request.user.is_staff else "Student"
        button = (
            '<span style="align-self:center;margin:0 6px;font-size:14px;font-weight:800;color:#0a0e4a">'
            f'&#128100; {escape(request.user.get_username())} ({role})</span>'
        ) + button
        if not request.user.is_staff:  # hide teacher links from students
            button += ('<style>a[href="/history/"],a[href="/evaluation/"],'
                       'a[href^="/admin/"]{display:none!important}</style>')
        response.content = response.content.replace(marker, marker + button.encode(), 1)
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))
        return response

    def _add_back(self, response):
        """Put a Back button at the bottom of every page."""
        if response.streaming or "text/html" not in response.get("Content-Type", ""):
            return
        if b"</body>" not in response.content:
            return
        button = (
            '<div class="no-print vv-back" style="text-align:center;padding:18px;position:relative;z-index:5">'
            '<button type="button" onclick="history.length > 1 ? history.back() : location.assign(\'/\')" '
            'style="width:auto;margin:0;padding:10px 30px;border:2px solid #4b4fc4;border-radius:999px;'
            'background:#fff;color:#0a0e4a;font-size:16px;font-weight:800;cursor:pointer">&larr; Back</button>'
            '</div><style>@media print{.vv-back{display:none!important}}</style>'
        )
        head, tag, tail = response.content.rpartition(b"</body>")
        response.content = head + button.encode() + tag + tail
        if response.has_header("Content-Length"):
            response["Content-Length"] = str(len(response.content))