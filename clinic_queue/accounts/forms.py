"""Forms for user registration and profile updates"""
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class StaffCreationForm(UserCreationForm):
    """Form to create a new staff member account"""

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "staff_type",
            "clinic",
            "phone_number",
        ]


class StaffProfileForm(forms.ModelForm):
    """Form for staff to update their own profile"""

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "phone_number",
            "current_room",
        ]
