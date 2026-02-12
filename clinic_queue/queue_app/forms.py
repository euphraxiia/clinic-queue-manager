"""Forms for patient check-in and queue management"""
from django import forms
from django.core.validators import RegexValidator

from .models import Ticket, ServiceType, Clinic


# SA phone number format
phone_validator = RegexValidator(
    regex=r"^(\+27|0)\d{9}$",
    message="Enter a valid SA phone number (e.g. 0821234567 or +27821234567)",
)

# SA ID number — 13 digits
id_number_validator = RegexValidator(
    regex=r"^\d{13}$",
    message="Enter a valid 13-digit SA ID number",
)


class PatientCheckinForm(forms.Form):
    """
    The form patients fill in when they arrive at the clinic
    Kept simple — only the essentials
    """

    patient_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Full name",
        }),
    )
    patient_phone = forms.CharField(
        max_length=15,
        required=False,
        validators=[phone_validator],
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "e.g. 0821234567",
        }),
    )
    patient_id_number = forms.CharField(
        max_length=13,
        required=False,
        validators=[id_number_validator],
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "SA ID number (optional)",
        }),
    )
    service_type = forms.ModelChoiceField(
        queryset=ServiceType.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-select"}),
        empty_label="Select a service",
    )
    clinic = forms.ModelChoiceField(
        queryset=Clinic.objects.filter(is_active=True),
        widget=forms.HiddenInput(),
        required=False,
    )
    reason_for_visit = forms.CharField(
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Brief reason for your visit (optional)",
        }),
    )
    is_priority = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        label="Priority patient (elderly, disabled, pregnant)",
    )


class CallNextPatientForm(forms.Form):
    """Form for staff to call the next patient in their queue"""

    service_type = forms.ModelChoiceField(
        queryset=ServiceType.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class TicketStatusForm(forms.Form):
    """Form for patients to check their ticket status"""

    ticket_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "e.g. GEN-045",
        }),
    )
