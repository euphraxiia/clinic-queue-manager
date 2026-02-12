"""
SMS notification service

Sends text messages to patients about their queue status
Supports multiple backends: Twilio, Africa's Talking, or
just printing to the console for development
"""
import logging
from typing import Optional

from django.conf import settings

from queue_app.models import Ticket, Notification

logger = logging.getLogger("queue_app")


def _get_sms_backend():
    """
    Pick which SMS gateway to use based on the settings
    Falls back to console output if nothing is configured
    """
    backend = settings.SMS_BACKEND

    if backend == "twilio":
        return TwilioBackend()
    elif backend == "africastalking":
        return AfricasTalkingBackend()
    else:
        return ConsoleBackend()


class ConsoleBackend:
    """Just print SMS messages to the console — good for development"""

    def send(self, phone_number: str, message: str) -> dict:
        logger.info("SMS to %s: %s", phone_number, message)
        print(f"\n--- SMS to {phone_number} ---\n{message}\n---")
        return {"status": "sent", "sms_id": "console-debug"}


class TwilioBackend:
    """Send real SMS messages via Twilio"""

    def send(self, phone_number: str, message: str) -> dict:
        try:
            from twilio.rest import Client

            client = Client(
                settings.TWILIO_ACCOUNT_SID,
                settings.TWILIO_AUTH_TOKEN,
            )
            sms = client.messages.create(
                body=message,
                from_=settings.TWILIO_PHONE_NUMBER,
                to=phone_number,
            )
            return {"status": "sent", "sms_id": sms.sid}
        except Exception as exc:
            logger.error("Twilio SMS failed: %s", exc)
            return {"status": "failed", "sms_id": "", "error": str(exc)}


class AfricasTalkingBackend:
    """Send SMS via Africa's Talking (popular in SA and East Africa)"""

    def send(self, phone_number: str, message: str) -> dict:
        try:
            import africastalking

            africastalking.initialize(
                settings.AT_USERNAME,
                settings.AT_API_KEY,
            )
            sms = africastalking.SMS
            response = sms.send(message, [phone_number])
            recipients = response.get("SMSMessageData", {}).get("Recipients", [])

            if recipients:
                return {
                    "status": "sent",
                    "sms_id": recipients[0].get("messageId", ""),
                }
            return {"status": "failed", "sms_id": ""}
        except Exception as exc:
            logger.error("Africa's Talking SMS failed: %s", exc)
            return {"status": "failed", "sms_id": "", "error": str(exc)}


def _send_sms(ticket: Ticket, message: str) -> Optional[Notification]:
    """
    Low-level function that actually sends the SMS and logs it
    All the public functions below use this
    """
    if not ticket.patient_phone:
        return None

    backend = _get_sms_backend()
    result = backend.send(ticket.patient_phone, message)

    notification = Notification.objects.create(
        ticket=ticket,
        message=message,
        phone_number=ticket.patient_phone,
        status=result.get("status", "failed"),
        sms_id=result.get("sms_id", ""),
        gateway_response=str(result),
    )

    return notification


def send_ticket_confirmation_sms(ticket: Ticket) -> Optional[Notification]:
    """Tell the patient their ticket number and estimated wait"""
    message = (
        f"Your ticket is {ticket.ticket_number}. "
        f"Position: {ticket.position_in_queue}. "
        f"Est. wait: {ticket.estimated_wait_minutes} min. "
        f"We will SMS you when you are getting close."
    )
    return _send_sms(ticket, message)


def send_ticket_called_sms(ticket: Ticket) -> Optional[Notification]:
    """Let the patient know they have been called"""
    room_info = f" Room {ticket.room}" if ticket.room else ""
    message = (
        f"Ticket {ticket.ticket_number}, please come to{room_info} now. "
        f"You are being called for your appointment."
    )
    return _send_sms(ticket, message)


def send_position_update_sms(ticket: Ticket) -> Optional[Notification]:
    """Update the patient on their current position"""
    message = (
        f"Queue update: You are now number {ticket.position_in_queue} "
        f"in the queue. Est. wait: {ticket.estimated_wait_minutes} min."
    )
    return _send_sms(ticket, message)


def send_nearly_ready_sms(ticket: Ticket) -> Optional[Notification]:
    """Let the patient know they are next"""
    message = (
        f"You are next in the queue! "
        f"Please wait near the consultation rooms. "
        f"Your ticket: {ticket.ticket_number}."
    )
    return _send_sms(ticket, message)
