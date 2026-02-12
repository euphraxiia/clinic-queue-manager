"""
Background tasks that run via Celery

Heavy stuff like SMS sending and stats calculation happens here
so it does not slow down the web requests
"""
import logging
from datetime import timedelta

from django.utils import timezone

from queue_app.models import Ticket, Clinic, ServiceType, QueueStats
from queue_app.services.wait_estimator import update_all_wait_times

logger = logging.getLogger("queue_app")


try:
    from celery import shared_task
except ImportError:
    # If Celery is not installed, provide a simple fallback that
    # just runs the function directly (useful for development)
    def shared_task(func):
        func.delay = func
        return func


@shared_task
def refresh_wait_times():
    """
    Recalculate wait times for all active queues
    Run this every 5 minutes via Celery Beat
    """
    clinics = Clinic.objects.filter(is_active=True)
    service_types = ServiceType.objects.filter(is_active=True)

    for clinic in clinics:
        for svc in service_types:
            waiting = Ticket.objects.filter(
                clinic=clinic,
                service_type=svc,
                status=Ticket.Status.WAITING,
            ).exists()

            if waiting:
                update_all_wait_times(svc, clinic)

    logger.info("Refreshed wait times for all active queues")


@shared_task
def calculate_daily_stats(date_str: str = None):
    """
    Calculate end-of-day statistics for all clinics
    Called at closing time or can be triggered manually
    """
    if date_str:
        from datetime import datetime
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    else:
        date = timezone.localdate()

    clinics = Clinic.objects.filter(is_active=True)

    for clinic in clinics:
        _calculate_stats_for_clinic(clinic, date)

    logger.info("Calculated daily stats for %s", date)


def _calculate_stats_for_clinic(clinic: Clinic, date) -> None:
    """Build QueueStats records for a single clinic on a given day"""
    service_types = ServiceType.objects.filter(is_active=True)

    for svc in service_types:
        tickets = Ticket.objects.filter(
            clinic=clinic,
            service_type=svc,
            issue_time__date=date,
        )

        if not tickets.exists():
            continue

        completed = tickets.filter(status=Ticket.Status.COMPLETED)

        # Calculate average wait time
        total_wait = 0
        total_service = 0
        max_wait = 0
        count = 0

        for t in completed:
            if t.called_time:
                wait = (t.called_time - t.issue_time).total_seconds() / 60
                total_wait += wait
                max_wait = max(max_wait, wait)
            if t.service_start_time and t.service_end_time:
                svc_time = (
                    t.service_end_time - t.service_start_time
                ).total_seconds() / 60
                total_service += svc_time
            count += 1

        avg_wait = total_wait / count if count else 0
        avg_service = total_service / count if count else 0

        # Work out peak hour
        hour_counts = {}
        for t in tickets:
            hour = t.issue_time.hour
            hour_counts[hour] = hour_counts.get(hour, 0) + 1

        peak_hour = max(hour_counts, key=hour_counts.get) if hour_counts else None

        # Work out patients per hour
        if clinic.opening_time and clinic.closing_time:
            opening_hours = (
                clinic.closing_time.hour - clinic.opening_time.hour
            )
            patients_per_hour = (
                tickets.count() / max(opening_hours, 1)
            )
        else:
            patients_per_hour = 0

        QueueStats.objects.update_or_create(
            clinic=clinic,
            date=date,
            service_type=svc,
            defaults={
                "total_patients": tickets.count(),
                "patients_completed": completed.count(),
                "patients_cancelled": tickets.filter(
                    status=Ticket.Status.CANCELLED
                ).count(),
                "patients_no_show": tickets.filter(
                    status=Ticket.Status.NO_SHOW
                ).count(),
                "avg_wait_time": round(avg_wait, 1),
                "avg_service_time": round(avg_service, 1),
                "max_wait_time": round(max_wait, 1),
                "patients_per_hour": round(patients_per_hour, 1),
                "peak_hour": peak_hour,
            },
        )
