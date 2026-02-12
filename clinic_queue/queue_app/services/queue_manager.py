"""
Queue management service

This is where the main queue logic lives — calling patients,
completing services, cancelling tickets, and recalculating
positions Staff interact with the queue through these functions
"""
import logging
from typing import Optional

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from queue_app.models import Ticket, ServiceType, Clinic
from queue_app.services.wait_estimator import update_all_wait_times
from queue_app.services.sms_notifier import (
    send_ticket_called_sms,
    send_position_update_sms,
    send_nearly_ready_sms,
)

logger = logging.getLogger("queue_app")


@transaction.atomic
def call_next_patient(
    service_type: ServiceType,
    staff_member: User,
    clinic: Clinic,
) -> Optional[Ticket]:
    """
    Get the next waiting patient and mark them as called

    Priority patients go first, then we go by check-in time
    After calling someone, we update the queue positions and
    let the next few people know they are getting closer
    """
    # Find the next ticket — priority patients first, then by arrival time
    next_ticket = (
        Ticket.objects.select_for_update()
        .filter(
            service_type=service_type,
            clinic=clinic,
            status=Ticket.Status.WAITING,
        )
        .order_by("-is_priority", "issue_time")
        .first()
    )

    if not next_ticket:
        logger.info("No waiting patients for %s", service_type.code)
        return None

    next_ticket.status = Ticket.Status.CALLED
    next_ticket.called_time = timezone.now()
    next_ticket.served_by = staff_member
    next_ticket.room = staff_member.current_room
    next_ticket.save(
        update_fields=["status", "called_time", "served_by", "room"]
    )

    logger.info(
        "Called ticket %s, served by %s in room %s",
        next_ticket.ticket_number,
        staff_member.full_display_name,
        staff_member.current_room,
    )

    # Let the patient know they have been called
    if next_ticket.patient_phone:
        send_ticket_called_sms(next_ticket)

    # Update the queue for everyone still waiting
    update_all_wait_times(service_type, clinic)

    # Notify the next few patients that they are getting close
    _notify_upcoming_patients(service_type, clinic)

    return next_ticket


@transaction.atomic
def start_service(ticket: Ticket) -> Ticket:
    """Mark a called patient as now being served"""
    if ticket.status != Ticket.Status.CALLED:
        raise ValueError(
            f"Cannot start service for ticket {ticket.ticket_number} "
            f"with status '{ticket.status}'"
        )

    ticket.status = Ticket.Status.SERVING
    ticket.service_start_time = timezone.now()
    ticket.save(update_fields=["status", "service_start_time"])

    logger.info("Started serving ticket %s", ticket.ticket_number)
    return ticket


@transaction.atomic
def complete_service(ticket: Ticket) -> Ticket:
    """Mark a ticket as completed after the patient has been served"""
    if ticket.status not in (Ticket.Status.SERVING, Ticket.Status.CALLED):
        raise ValueError(
            f"Cannot complete ticket {ticket.ticket_number} "
            f"with status '{ticket.status}'"
        )

    now = timezone.now()
    ticket.status = Ticket.Status.COMPLETED
    ticket.service_end_time = now

    # If they went straight from called to completed, set the start time too
    if not ticket.service_start_time:
        ticket.service_start_time = ticket.called_time or now

    ticket.save(
        update_fields=["status", "service_end_time", "service_start_time"]
    )

    logger.info("Completed ticket %s", ticket.ticket_number)

    # Recalculate positions for the rest of the queue
    update_all_wait_times(ticket.service_type, ticket.clinic)

    return ticket


@transaction.atomic
def cancel_ticket(ticket: Ticket) -> Ticket:
    """Cancel a ticket and update the queue"""
    if ticket.status in (Ticket.Status.COMPLETED, Ticket.Status.CANCELLED):
        raise ValueError(
            f"Ticket {ticket.ticket_number} is already {ticket.status}"
        )

    ticket.status = Ticket.Status.CANCELLED
    ticket.save(update_fields=["status"])

    logger.info("Cancelled ticket %s", ticket.ticket_number)

    # Everyone behind them moves up
    update_all_wait_times(ticket.service_type, ticket.clinic)

    return ticket


@transaction.atomic
def mark_no_show(ticket: Ticket) -> Ticket:
    """Mark a called patient who did not pitch up as a no-show"""
    if ticket.status != Ticket.Status.CALLED:
        raise ValueError(
            f"Can only mark called tickets as no-show, "
            f"ticket {ticket.ticket_number} is '{ticket.status}'"
        )

    ticket.status = Ticket.Status.NO_SHOW
    ticket.save(update_fields=["status"])

    logger.info("Marked ticket %s as no-show", ticket.ticket_number)

    update_all_wait_times(ticket.service_type, ticket.clinic)

    return ticket


def get_queue_status(
    service_type: ServiceType,
    clinic: Clinic,
) -> dict:
    """
    Get a snapshot of the current queue for a service type
    Used for the queue display board and staff dashboard
    """
    tickets = Ticket.objects.filter(
        service_type=service_type,
        clinic=clinic,
        status__in=[
            Ticket.Status.WAITING,
            Ticket.Status.CALLED,
            Ticket.Status.SERVING,
        ],
    ).select_related("served_by")

    currently_serving = tickets.filter(
        status=Ticket.Status.SERVING
    ).first()

    called = tickets.filter(status=Ticket.Status.CALLED).first()

    waiting = tickets.filter(
        status=Ticket.Status.WAITING
    ).order_by("-is_priority", "issue_time")

    return {
        "service_type": service_type,
        "currently_serving": currently_serving,
        "called": called,
        "waiting_count": waiting.count(),
        "waiting_tickets": list(waiting[:5]),
        "next_ticket": waiting.first(),
    }


def get_daily_summary(clinic: Clinic, date=None) -> dict:
    """Pull together stats for the day — useful for the admin dashboard"""
    if date is None:
        date = timezone.localdate()

    tickets = Ticket.objects.filter(clinic=clinic, issue_time__date=date)

    completed = tickets.filter(status=Ticket.Status.COMPLETED)

    # Work out the average wait time for completed tickets
    total_wait = 0
    total_service = 0
    count = 0

    for ticket in completed:
        if ticket.called_time:
            wait = (ticket.called_time - ticket.issue_time).total_seconds() / 60
            total_wait += wait
        if ticket.service_start_time and ticket.service_end_time:
            service = (
                ticket.service_end_time - ticket.service_start_time
            ).total_seconds() / 60
            total_service += service
        count += 1

    avg_wait = total_wait / count if count else 0
    avg_service = total_service / count if count else 0

    return {
        "date": date,
        "total_checked_in": tickets.count(),
        "completed": completed.count(),
        "cancelled": tickets.filter(status=Ticket.Status.CANCELLED).count(),
        "no_shows": tickets.filter(status=Ticket.Status.NO_SHOW).count(),
        "still_waiting": tickets.filter(status=Ticket.Status.WAITING).count(),
        "avg_wait_time": round(avg_wait, 1),
        "avg_service_time": round(avg_service, 1),
    }


def _notify_upcoming_patients(
    service_type: ServiceType,
    clinic: Clinic,
) -> None:
    """
    Send SMS updates to patients who are getting close to the front
    We let the next 3 people know their updated position
    """
    from django.conf import settings

    threshold = settings.QUEUE_SETTINGS.get("SMS_POSITION_THRESHOLD", 3)

    upcoming = (
        Ticket.objects.filter(
            service_type=service_type,
            clinic=clinic,
            status=Ticket.Status.WAITING,
        )
        .order_by("-is_priority", "issue_time")[:threshold]
    )

    for ticket in upcoming:
        if not ticket.patient_phone:
            continue

        if ticket.position_in_queue == 1:
            send_nearly_ready_sms(ticket)
        else:
            send_position_update_sms(ticket)
