"""
REST API views for the queue system

These endpoints can be used by mobile apps, display screens,
or any other client that needs to talk to the queue system
"""
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Ticket, ServiceType, Clinic
from .serializers import TicketSerializer, QueueStatusSerializer
from .services.ticket_generator import generate_ticket
from .services.queue_manager import (
    call_next_patient,
    complete_service,
    get_queue_status,
    get_daily_summary,
)
from .services.sms_notifier import send_ticket_confirmation_sms
from .services.wait_estimator import calculate_wait_time_for_position


class AllowAny(permissions.AllowAny):
    """Patients do not need to log in"""
    pass


@api_view(["POST"])
@permission_classes([AllowAny])
def create_ticket_api(request):
    """Create a new ticket via the API"""
    data = request.data

    service_type = get_object_or_404(ServiceType, pk=data.get("service_type"))
    clinic = get_object_or_404(Clinic, pk=data.get("clinic", 1))

    ticket = generate_ticket(
        service_type=service_type,
        clinic=clinic,
        patient_name=data.get("patient_name", ""),
        patient_phone=data.get("patient_phone", ""),
        patient_id_number=data.get("patient_id_number", ""),
        reason_for_visit=data.get("reason_for_visit", ""),
        is_priority=data.get("is_priority", False),
    )

    wait = calculate_wait_time_for_position(service_type, ticket.position_in_queue)
    ticket.estimated_wait_minutes = wait
    ticket.save(update_fields=["estimated_wait_minutes"])

    if ticket.patient_phone:
        send_ticket_confirmation_sms(ticket)

    serializer = TicketSerializer(ticket)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_ticket_status_api(request, ticket_number: str):
    """Look up a ticket by its number"""
    ticket = get_object_or_404(
        Ticket,
        ticket_number=ticket_number.upper(),
        issue_time__date=timezone.localdate(),
    )
    serializer = TicketSerializer(ticket)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([AllowAny])
def get_queue_api(request, service_code: str):
    """Get the current queue for a service type"""
    service_type = get_object_or_404(ServiceType, code=service_code.upper())
    clinic_id = request.query_params.get("clinic", None)

    if clinic_id:
        clinic = get_object_or_404(Clinic, pk=clinic_id)
    else:
        clinic = Clinic.objects.filter(is_active=True).first()

    queue = get_queue_status(service_type, clinic)
    serializer = QueueStatusSerializer(queue)
    return Response(serializer.data)


@api_view(["PUT"])
def call_next_api(request, service_type_id: int):
    """Staff calls the next patient (API endpoint)"""
    service_type = get_object_or_404(ServiceType, pk=service_type_id)
    clinic = request.user.clinic or Clinic.objects.filter(is_active=True).first()

    ticket = call_next_patient(service_type, request.user, clinic)

    if not ticket:
        return Response(
            {"detail": "No patients waiting."},
            status=status.HTTP_404_NOT_FOUND,
        )

    serializer = TicketSerializer(ticket)
    return Response(serializer.data)


@api_view(["PUT"])
def complete_ticket_api(request, ticket_id: int):
    """Mark a ticket as completed (API endpoint)"""
    ticket = get_object_or_404(Ticket, pk=ticket_id)

    try:
        complete_service(ticket)
    except ValueError as exc:
        return Response(
            {"detail": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = TicketSerializer(ticket)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([AllowAny])
def today_stats_api(request):
    """Get today's queue statistics"""
    clinic_id = request.query_params.get("clinic", None)
    if clinic_id:
        clinic = get_object_or_404(Clinic, pk=clinic_id)
    else:
        clinic = Clinic.objects.filter(is_active=True).first()

    summary = get_daily_summary(clinic)
    return Response(summary)
