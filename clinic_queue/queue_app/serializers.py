"""Serializers for the queue API"""
from rest_framework import serializers
from .models import Ticket, ServiceType, Clinic


class ServiceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceType
        fields = [
            "id", "name", "code", "description",
            "avg_service_time_minutes", "priority_level", "colour_code",
        ]


class ClinicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clinic
        fields = [
            "id", "name", "address", "province",
            "phone_number", "opening_time", "closing_time",
        ]


class TicketSerializer(serializers.ModelSerializer):
    service_type_detail = ServiceTypeSerializer(source="service_type", read_only=True)
    clinic_detail = ClinicSerializer(source="clinic", read_only=True)
    wait_time_so_far = serializers.IntegerField(read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id", "uuid", "ticket_number", "service_type", "service_type_detail",
            "clinic", "clinic_detail", "patient_name", "status",
            "position_in_queue", "estimated_wait_minutes", "wait_time_so_far",
            "issue_time", "called_time", "service_start_time",
            "service_end_time", "room",
        ]


class QueueStatusSerializer(serializers.Serializer):
    """Serializer for the queue status snapshot"""
    service_type = ServiceTypeSerializer()
    currently_serving = TicketSerializer(allow_null=True)
    called = TicketSerializer(allow_null=True)
    waiting_count = serializers.IntegerField()
    waiting_tickets = TicketSerializer(many=True)
