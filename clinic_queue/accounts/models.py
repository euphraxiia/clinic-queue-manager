"""
Custom user model and staff profiles for the clinic system

We extend Django's built-in user model to keep track of staff types,
which clinic they belong to, and what service they are currently handling
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user with extra fields for clinic staff"""

    class StaffType(models.TextChoices):
        RECEPTIONIST = "receptionist", "Receptionist"
        NURSE = "nurse", "Nurse"
        DOCTOR = "doctor", "Doctor"
        ADMIN = "admin", "Admin"
        PHARMACIST = "pharmacist", "Pharmacist"

    staff_type = models.CharField(
        max_length=20,
        choices=StaffType.choices,
        blank=True,
        default="",
    )
    clinic = models.ForeignKey(
        "queue_app.Clinic",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="staff_members",
    )
    phone_number = models.CharField(max_length=15, blank=True)
    is_on_duty = models.BooleanField(default=False)
    current_service_type = models.ForeignKey(
        "queue_app.ServiceType",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_staff",
    )
    current_room = models.CharField(
        max_length=20,
        blank=True,
        help_text="Room number or name where this staff member is working",
    )

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        if self.first_name:
            return f"{self.first_name} {self.last_name} ({self.get_staff_type_display()})"
        return self.username

    @property
    def full_display_name(self) -> str:
        """Return a friendly display name for staff members"""
        if self.staff_type == self.StaffType.DOCTOR:
            return f"Dr {self.last_name}"
        if self.staff_type == self.StaffType.NURSE:
            return f"Sr {self.last_name}"
        return f"{self.first_name} {self.last_name}"
