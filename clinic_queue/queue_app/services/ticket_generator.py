"""
Ticket generation service

Handles creating unique ticket numbers for each service type
The format is PREFIX-NNN where PREFIX is the service code and
NNN is the sequential number for the day
"""
import logging
from typing import Optional

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from queue_app.models import Ticket, ServiceType, Clinic

logger = logging.getLogger("queue_app")


def _get_next_sequence_number(service_type: ServiceType, clinic: Clinic) -> int:
    """
    Work out the next ticket number for this service type today
    We look at the highest number issued today and add one
    """
    today = timezone.localdate()
    prefix = f"{service_type.code}-"

    last_ticket = (
        Ticket.objects.filter(
            service_type=service_type,
            clinic=clinic,
            issue_time__date=today,
            ticket_number__startswith=prefix,
        )
        .order_by("-ticket_number")
        .first()
    )

    if last_ticket:
        # Pull the number part out of something like "GEN-045"
        try:
            last_number = int(last_ticket.ticket_number.split("-")[1])
            return last_number + 1
        except (IndexError, ValueError):
            pass

    return 1


@transaction.atomic
def generate_ticket(
    service_type: ServiceType,
    clinic: Clinic,
    patient_name: str,
    patient_phone: str = "",
    patient_id_number: str = "",
    reason_for_visit: str = "",
    is_priority: bool = False,
) -> Ticket:
    """
    Create a new ticket for a patient

    This runs inside a transaction to make sure we don't hand out
    duplicate ticket numbers, even when lots of people are checking
    in at the same time
    """
    sequence = _get_next_sequence_number(service_type, clinic)
    ticket_number = f"{service_type.code}-{sequence:03d}"

    # Double-check the number is not taken (just in case)
    while Ticket.objects.filter(ticket_number=ticket_number).exists():
        sequence += 1
        ticket_number = f"{service_type.code}-{sequence:03d}"

    # Count how many people are waiting in this queue
    waiting_count = Ticket.objects.filter(
        service_type=service_type,
        clinic=clinic,
        status=Ticket.Status.WAITING,
    ).count()

    position = waiting_count + 1

    ticket = Ticket.objects.create(
        ticket_number=ticket_number,
        service_type=service_type,
        clinic=clinic,
        patient_name=patient_name,
        patient_phone=patient_phone,
        patient_id_number=patient_id_number,
        reason_for_visit=reason_for_visit,
        is_priority=is_priority,
        position_in_queue=position,
        status=Ticket.Status.WAITING,
    )

    logger.info(
        "Ticket %s generated for %s at %s (position %d)",
        ticket_number,
        patient_name,
        clinic.name,
        position,
    )

    return ticket
