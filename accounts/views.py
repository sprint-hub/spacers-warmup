from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import SignInForm, SignUpForm
from .tokens import attach_token_cookies, clear_token_cookies, issue_tokens


def _safe_next_url(request, default):
    """Only follow ``next`` when it points back to this host."""
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return default


def _sign_in_response(request, user):
    login(request, user)
    response = redirect(_safe_next_url(request, reverse("tasks:list_index")))
    return attach_token_cookies(response, issue_tokens(user))


def signup(request):
    if request.user.is_authenticated:
        return redirect("tasks:list_index")

    form = SignUpForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        return _sign_in_response(request, form.save())

    return render(request, "accounts/signup.html", {"form": form})


def signin(request):
    if request.user.is_authenticated:
        return redirect("tasks:list_index")

    form = SignInForm(request, data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        return _sign_in_response(request, form.get_user())

    return render(
        request,
        "accounts/signin.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@require_POST
def signout(request):
    logout(request)
    return clear_token_cookies(redirect("accounts:signin"))
