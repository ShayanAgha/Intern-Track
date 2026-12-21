import hashlib
import hmac
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.views import LogoutView, PasswordChangeView
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponseForbidden, HttpResponseRedirect
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme

from apps.accounts.forms import (
    AccountPasswordChangeForm,
    EmailLoginForm,
    EmployerRegistrationForm,
    StudentRegistrationForm,
)
from apps.accounts.models import User
from apps.accounts.permissions import require_role
from apps.accounts.services import (
    clear_login_failures,
    home_url_for,
    login_is_locked,
    record_login_failure,
)
from apps.audit.services import record_event
from apps.notifications.services import notify_officers

logger = logging.getLogger(__name__)


def _email_fingerprint(email):
    return hashlib.sha256(email.casefold().encode()).hexdigest()


def register_student(request):
    if request.user.is_authenticated:
        return redirect(home_url_for(request.user))
    form = StudentRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save_user()
        record_event(request, "register", actor=user, target=user)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request, "Complete your profile and upload a CV before applying."
        )
        return redirect("student_profile")
    return render(
        request, "accounts/register.html", {"form": form, "role_label": "Student"}
    )


def register_employer(request):
    if request.user.is_authenticated:
        return redirect(home_url_for(request.user))
    form = EmployerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save_user()
        record_event(request, "register", actor=user, target=user)
        company = user.company
        notify_officers(
            "company_pending_review",
            "New company registration",
            f"{company.name} is awaiting review.",
            reverse("employers:officer_company_detail", args=[company.pk]),
        )
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request,
            "Your company registration is awaiting placement office approval.",
        )
        return redirect("employer_pending")
    return render(
        request, "accounts/register.html", {"form": form, "role_label": "Employer"}
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect(home_url_for(request.user))
    form = EmailLoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        if login_is_locked(email):
            record_event(
                request,
                "login_locked",
                metadata={"email_hash": _email_fingerprint(email)},
            )
            messages.error(request, "Too many unsuccessful attempts. Try again later.")
        else:
            user_record = User.objects.filter(email__iexact=email).first()
            if user_record and not user_record.is_active:
                record_event(
                    request,
                    "login_failed",
                    target=user_record,
                    metadata={"reason": "inactive"},
                )
                messages.error(
                    request, "This account is disabled. Contact the placement office."
                )
            else:
                user = authenticate(
                    request, email=email, password=form.cleaned_data["password"]
                )
                if user is None:
                    email_hash = _email_fingerprint(email)
                    logger.warning("login_failed email_hash=%s", email_hash)
                    record_event(
                        request, "login_failed", metadata={"email_hash": email_hash}
                    )
                    if record_login_failure(email):
                        messages.error(
                            request, "Too many unsuccessful attempts. Try again later."
                        )
                    else:
                        messages.error(request, "Invalid email or password.")
                else:
                    clear_login_failures(email)
                    login(request, user)
                    record_event(request, "login_success", actor=user, target=user)
                    requested = request.POST.get("next") or request.GET.get("next")
                    if requested and url_has_allowed_host_and_scheme(
                        requested,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        return HttpResponseRedirect(requested)
                    return redirect(home_url_for(user))
    return render(request, "accounts/login.html", {"form": form})


class AccountLogoutView(LogoutView):
    next_page = reverse_lazy("home")


class AccountPasswordChangeView(PasswordChangeView):
    form_class = AccountPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("password_change_done")


@require_role(User.Role.EMPLOYER)
def employer_pending(request):
    return render(
        request,
        "accounts/employer_pending.html",
        {"company": getattr(request.user, "company", None)},
    )


def bootstrap_officer(request):
    """One-time officer signup for hosts without shell access.

    Active only while BOOTSTRAP_TOKEN is configured; refuses to run once any
    officer account exists. Remove the env var after first use.
    """
    token = getattr(settings, "BOOTSTRAP_TOKEN", "")
    if not token:
        raise Http404
    if User.objects.filter(role=User.Role.OFFICER).exists():
        raise Http404
    if request.method != "POST":
        return render(request, "accounts/bootstrap_officer.html")
    if not hmac.compare_digest(request.POST.get("token", ""), token):
        return HttpResponseForbidden("Invalid bootstrap token.")
    email = request.POST.get("email", "").strip().lower()
    full_name = request.POST.get("full_name", "").strip()
    password = request.POST.get("password", "")
    errors = {}
    if not email:
        errors["email"] = "Email is required."
    elif User.objects.filter(email__iexact=email).exists():
        errors["email"] = "An account with that email already exists."
    if not full_name:
        errors["full_name"] = "Full name is required."
    try:
        validate_password(password)
    except ValidationError as exc:
        errors["password"] = " ".join(exc.messages)
    if errors:
        return render(
            request,
            "accounts/bootstrap_officer.html",
            {"errors": errors, "email": email, "full_name": full_name},
            status=400,
        )
    user = User.objects.create_user(
        email=email,
        password=password,
        full_name=full_name,
        role=User.Role.OFFICER,
        is_staff=True,
    )
    record_event(request, "officer_bootstrapped", actor=user, target=user)
    messages.success(request, f"Placement officer {email} created. Please log in.")
    return redirect("login")


def registration_options(request):
    if request.user.is_authenticated:
        return redirect(home_url_for(request.user))
    return render(request, "accounts/register_options.html")


def forbidden(request, exception=None):
    return render(request, "errors/403.html", status=403)


def not_found(request, exception=None):
    return render(request, "errors/404.html", status=404)


def server_error(request):
    return render(request, "errors/500.html", status=500)
