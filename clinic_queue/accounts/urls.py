"""URL patterns for the accounts app"""
from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.StaffLoginView.as_view(), name="login"),
    path("logout/", views.StaffLogoutView.as_view(), name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("staff/", views.staff_list_view, name="staff_list"),
    path("staff/create/", views.staff_create_view, name="staff_create"),
    path("staff/<int:user_id>/toggle-duty/", views.toggle_duty_view, name="toggle_duty"),
]
