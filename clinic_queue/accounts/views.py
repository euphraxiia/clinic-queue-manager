"""Views for authentication and staff management"""
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST

from .forms import StaffCreationForm, StaffProfileForm
from .models import User


def is_admin(user) -> bool:
    """Check whether the user has admin privileges"""
    return user.is_superuser or user.staff_type == User.StaffType.ADMIN


class StaffLoginView(LoginView):
    """Login page for clinic staff"""
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class StaffLogoutView(LogoutView):
    """Log out and redirect to home page"""
    next_page = "/"


@login_required
def profile_view(request):
    """Let staff update their own profile details"""
    if request.method == "POST":
        form = StaffProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = StaffProfileForm(instance=request.user)

    return render(request, "accounts/profile.html", {"form": form})


@login_required
@user_passes_test(is_admin)
def staff_list_view(request):
    """Show all staff members — only admins can see this"""
    staff = User.objects.filter(is_active=True).exclude(staff_type="")
    return render(request, "accounts/staff_list.html", {"staff_members": staff})


@login_required
@user_passes_test(is_admin)
def staff_create_view(request):
    """Create a new staff account — admin only"""
    if request.method == "POST":
        form = StaffCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Account created for {user.first_name}.")
            return redirect("accounts:staff_list")
    else:
        form = StaffCreationForm()

    return render(request, "accounts/staff_form.html", {"form": form})


@login_required
@user_passes_test(is_admin)
@require_POST
def toggle_duty_view(request, user_id: int):
    """Toggle a staff member on or off duty"""
    staff = get_object_or_404(User, pk=user_id)
    staff.is_on_duty = not staff.is_on_duty
    staff.save(update_fields=["is_on_duty"])
    status = "on duty" if staff.is_on_duty else "off duty"
    messages.info(request, f"{staff.first_name} is now {status}.")
    return redirect("accounts:staff_list")
