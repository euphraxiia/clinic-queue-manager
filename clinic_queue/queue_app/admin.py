"""Django admin setup for the queue models"""
from django.contrib import admin
from .models import Clinic, ServiceType, Ticket, QueueStats, Notification


@admin.register(Clinic)
class ClinicAdmin(admin.ModelAdmin):
    list_display = [
        "name", "province", "phone_number", "opening_time",
        "closing_time", "is_active",
    ]
    list_filter = ["province", "is_active"]
    search_fields = ["name", "address"]


@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = [
        "name", "code", "avg_service_time_minutes",
        "priority_level", "colour_code", "is_active",
    ]
    list_filter = ["priority_level", "is_active"]
    search_fields = ["name", "code"]


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = [
        "ticket_number", "patient_name", "service_type",
        "clinic", "status", "position_in_queue",
        "estimated_wait_minutes", "issue_time", "served_by",
    ]
    list_filter = ["status", "service_type", "clinic", "issue_time"]
    search_fields = [
        "ticket_number", "patient_name", "patient_phone",
        "patient_id_number",
    ]
    readonly_fields = [
        "ticket_number", "uuid", "issue_time", "called_time",
        "service_start_time", "service_end_time",
    ]
    date_hierarchy = "issue_time"
    raw_id_fields = ["served_by"]


@admin.register(QueueStats)
class QueueStatsAdmin(admin.ModelAdmin):
    list_display = [
        "clinic", "date", "service_type", "total_patients",
        "patients_completed", "avg_wait_time", "avg_service_time",
        "peak_hour",
    ]
    list_filter = ["clinic", "date", "service_type"]
    date_hierarchy = "date"


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        "ticket", "phone_number", "status", "sent_time", "sms_id",
    ]
    list_filter = ["status", "sent_time"]
    search_fields = ["phone_number", "sms_id"]
    readonly_fields = ["sent_time"]
