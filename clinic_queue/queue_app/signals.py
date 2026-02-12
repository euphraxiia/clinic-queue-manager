"""
Django signals for automatic queue updates

When a ticket's status changes, we recalculate the queue positions
for everyone still waiting This keeps the wait time estimates fresh
"""
import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Ticket

logger = logging.getLogger("queue_app")


@receiver(post_save, sender=Ticket)
def update_queue_on_status_change(sender, instance, **kwargs):
    """
    Whenever a ticket is saved with a terminal status, we log
    the status change The actual queue recalculation is handled
    in the service layer to keep things predictable
    """
    if kwargs.get("created"):
        logger.info(
            "New ticket created: %s for %s",
            instance.ticket_number,
            instance.patient_name,
        )
    else:
        logger.info(
            "Ticket %s status updated to %s",
            instance.ticket_number,
            instance.status,
        )
