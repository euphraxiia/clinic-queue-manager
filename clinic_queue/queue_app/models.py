"""
Models for the clinic queue management system

These models keep track of clinics, service types, patient tickets,
queue statistics, and SMS notifications The ticket model is at the
heart of the whole system — every patient interaction starts with one
"""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Clinic(models.Model):
    """A public health clinic that uses the queue system"""

    name = models.CharField(max_length=200)
    address = models.TextField()
    province = models.CharField(max_length=50)
    phone_number = models.CharField(max_length=15, blank=True)
    opening_time = models.TimeField(default="07:30")
    closing_time = models.TimeField(default="16:00")
    avg_consultation_time = models.PositiveIntegerField(
        default=15,
        help_text="Average consultation time in minutes across all services",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def is_open(self) -> bool:
        """Check if the clinic is currently open"""
        now = timezone.localtime().time()
        return self.opening_time <= now <= self.closing_time


class ServiceType(models.Model):
    """
    The different kinds of services a clinic offers.
    Each service type gets its own queue.
    """

    class PriorityLevel(models.IntegerChoices):
        LOW = 1, "Low"
        NORMAL = 2, "Normal"
        HIGH = 3, "High"
        URGENT = 4, "Urgent"

    name = models.CharField(max_length=100)
    code = models.CharField(
        max_length=5,
        unique=True,
        help_text="Short code like GEN, CHR, FAM",
    )
    description = models.TextField(blank=True)
    avg_service_time_minutes = models.PositiveIntegerField(
        default=15,
        help_text="How long this service usually takes, in minutes",
    )
    priority_level = models.IntegerField(
        choices=PriorityLevel.choices,
        default=PriorityLevel.NORMAL,
    )
    colour_code = models.CharField(
        max_length=7,
        default="#3B82F6",
        help_text="Hex colour for display boards, e.g. #3B82F6",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-priority_level", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Ticket(models.Model):
    """
    A single patient visit in the queue.

    The ticket tracks everything from check-in to service completion.
    The ticket_number is what gets displayed on the board and called
    out in the waiting room.
    """

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        CALLED = "called", "Called"
        SERVING = "serving", "Serving"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        NO_SHOW = "no_show", "No Show"

    # Unique reference for this ticket
    ticket_number = models.CharField(max_length=20, unique=True, db_index=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)

    # Which service and clinic
    service_type = models.ForeignKey(
        ServiceType,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.PROTECT,
        related_name="tickets",
    )

    # Patient details
    patient_name = models.CharField(max_length=200)
    patient_phone = models.CharField(max_length=15, blank=True)
    patient_id_number = models.CharField(
        max_length=13,
        blank=True,
        help_text="SA ID number (optional)",
    )
    reason_for_visit = models.TextField(blank=True)
    is_priority = models.BooleanField(
        default=False,
        help_text="Mark if the patient needs priority attention",
    )

    # Queue tracking
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.WAITING,
        db_index=True,
    )
    position_in_queue = models.PositiveIntegerField(default=0)
    estimated_wait_minutes = models.PositiveIntegerField(default=0)

    # Timestamps
    issue_time = models.DateTimeField(default=timezone.now, db_index=True)
    called_time = models.DateTimeField(null=True, blank=True)
    service_start_time = models.DateTimeField(null=True, blank=True)
    service_end_time = models.DateTimeField(null=True, blank=True)

    # Staff who served the patient
    served_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="served_tickets",
    )
    room = models.CharField(max_length=20, blank=True)

    # Soft delete
    is_deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ["issue_time"]
        indexes = [
            models.Index(fields=["status", "service_type", "issue_time"]),
            models.Index(fields=["clinic", "issue_time"]),
            models.Index(fields=["status", "issue_time"]),
        ]

    def __str__(self):
        return f"{self.ticket_number} - {self.patient_name}"

    @property
    def wait_time_so_far(self) -> int:
        """How many minutes this patient has been waiting since check-in"""
        if self.status == self.Status.WAITING:
            delta = timezone.now() - self.issue_time
            return int(delta.total_seconds() / 60)
        if self.called_time:
            delta = self.called_time - self.issue_time
            return int(delta.total_seconds() / 60)
        return 0

    @property
    def service_duration(self) -> int:
        """How long the actual service took, in minutes"""
        if self.service_start_time and self.service_end_time:
            delta = self.service_end_time - self.service_start_time
            return int(delta.total_seconds() / 60)
        return 0

    @property
    def is_active(self) -> bool:
        """Check whether this ticket is still in the queue"""
        return self.status in (
            self.Status.WAITING,
            self.Status.CALLED,
            self.Status.SERVING,
        )


class QueueStats(models.Model):
    """
    Daily summary statistics for a clinic.
    Gets calculated at the end of each day or on demand.
    """

    clinic = models.ForeignKey(
        Clinic,
        on_delete=models.CASCADE,
        related_name="stats",
    )
    date = models.DateField(db_index=True)
    service_type = models.ForeignKey(
        ServiceType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="stats",
    )
    total_patients = models.PositiveIntegerField(default=0)
    patients_completed = models.PositiveIntegerField(default=0)
    patients_cancelled = models.PositiveIntegerField(default=0)
    patients_no_show = models.PositiveIntegerField(default=0)
    avg_wait_time = models.FloatField(default=0, help_text="In minutes")
    avg_service_time = models.FloatField(default=0, help_text="In minutes")
    max_wait_time = models.FloatField(default=0, help_text="In minutes")
    patients_per_hour = models.FloatField(default=0)
    peak_hour = models.IntegerField(
        null=True,
        blank=True,
        help_text="Hour of the day with the most check-ins (0-23)",
    )

    class Meta:
        verbose_name_plural = "Queue stats"
        unique_together = ["clinic", "date", "service_type"]
        ordering = ["-date"]

    def __str__(self):
        svc = self.service_type.code if self.service_type else "ALL"
        return f"{self.clinic.name} - {self.date} - {svc}"


class Notification(models.Model):
    """Track SMS messages sent to patients"""

    class DeliveryStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        DELIVERED = "delivered", "Delivered"
        FAILED = "failed", "Failed"

    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    message = models.TextField()
    phone_number = models.CharField(max_length=15)
    sent_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=15,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
    )
    gateway_response = models.TextField(blank=True)
    sms_id = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["-sent_time"]

    def __str__(self):
        return f"SMS to {self.phone_number} - {self.status}"
