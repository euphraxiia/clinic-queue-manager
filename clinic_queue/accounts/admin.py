"""Admin registration for user accounts"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom admin for our extended user model"""

    list_display = [
        "username",
        "first_name",
        "last_name",
        "staff_type",
        "clinic",
        "is_on_duty",
        "is_active",
    ]
    list_filter = ["staff_type", "clinic", "is_on_duty", "is_active"]
    search_fields = ["username", "first_name", "last_name", "email"]

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Clinic Details",
            {
                "fields": (
                    "staff_type",
                    "clinic",
                    "phone_number",
                    "is_on_duty",
                    "current_service_type",
                    "current_room",
                ),
            },
        ),
    )
