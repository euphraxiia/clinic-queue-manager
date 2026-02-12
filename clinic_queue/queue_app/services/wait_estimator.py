"""
Wait time estimation

Works out roughly how long a patient will have to wait based on
the number of people ahead of them in the queue, the average
service time, and what is happening right now
"""
import logging
from typing import Optional

from django.conf import settings
from django.utils import timezone

from queue_app.models import Ticket, ServiceType

logger = logging.getLogger("queue_app")


def get_current_serving_ticket(
    service_type: ServiceType,
) -> Optional[Ticket]:
    """Find the ticket that is being served right now for a given service"""
    return (
        Ticket.objects.filter(
            service_type=service_type,
            status=Ticket.Status.SERVING,
        )
        .order_by("-service_start_time")
        .first()
    )


def count_tickets_ahead(ticket: Ticket) -> int:
    """Count how many people are ahead of this patient in the queue"""
    return Ticket.objects.filter(
        service_type=ticket.service_type,
        clinic=ticket.clinic,
        status__in=[
            Ticket.Status.WAITING,
            Ticket.Status.CALLED,
        ],
        issue_time__lt=ticket.issue_time,
    ).count()


def calculate_wait_time(ticket: Ticket) -> int:
    """
    Work out how long this patient will probably have to wait

    We take the number of people ahead, multiply by the average
    service time, and then add a small buffer because things
    never go exactly to plan
    """
    tickets_ahead = count_tickets_ahead(ticket)
    avg_time = ticket.service_type.avg_service_time_minutes

    # Check if someone is busy being served right now
    current = get_current_serving_ticket(ticket.service_type)
    remaining_time = 0.0

    if current and current.service_start_time:
        elapsed = (timezone.now() - current.service_start_time).total_seconds() / 60
        remaining_time = max(0, avg_time - elapsed)

    # Total estimated wait
    total_wait = remaining_time + (tickets_ahead * avg_time)

    # Add a buffer for variability
    buffer_percent = settings.QUEUE_SETTINGS.get("WAIT_TIME_BUFFER_PERCENT", 10)
    buffered = total_wait * (1 + buffer_percent / 100)

    return max(0, int(buffered))


def calculate_wait_time_for_position(
    service_type: ServiceType,
    position: int,
) -> int:
    """
    Estimate the wait for a given position in the queue
    Useful when generating a brand new ticket
    """
    avg_time = service_type.avg_service_time_minutes
    buffer_percent = settings.QUEUE_SETTINGS.get("WAIT_TIME_BUFFER_PERCENT", 10)
    total = position * avg_time * (1 + buffer_percent / 100)
    return max(0, int(total))


def update_all_wait_times(service_type: ServiceType, clinic) -> None:
    """
    Recalculate wait times for everyone still waiting in this queue
    Called after someone is served or a ticket is cancelled
    """
    waiting_tickets = Ticket.objects.filter(
        service_type=service_type,
        clinic=clinic,
        status=Ticket.Status.WAITING,
    ).order_by("issue_time")

    for idx, ticket in enumerate(waiting_tickets):
        ticket.position_in_queue = idx + 1
        ticket.estimated_wait_minutes = calculate_wait_time(ticket)

    # Bulk update to save database round trips
    Ticket.objects.bulk_update(
        waiting_tickets,
        ["position_in_queue", "estimated_wait_minutes"],
    )

    logger.info(
        "Updated wait times for %d tickets in %s queue",
        waiting_tickets.count(),
        service_type.code,
    )
