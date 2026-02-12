"""Helper functions used across the queue app"""
from datetime import datetime, time
from typing import Optional

from django.utils import timezone


def format_minutes(minutes: int) -> str:
    """
    Turn a number of minutes into a friendly string
    e.g 90 becomes '1 hr 30 min', 5 becomes '5 min'
    """
    if minutes < 1:
        return "Less than a minute"
    if minutes < 60:
        return f"{minutes} min"

    hours = minutes // 60
    remaining = minutes % 60

    if remaining == 0:
        return f"{hours} hr" if hours == 1 else f"{hours} hrs"
    return f"{hours} hr {remaining} min"


def format_sa_phone(phone: str) -> str:
    """
    Normalise a phone number to the +27 format
    Handles both 0821234567 and +27821234567 inputs
    """
    phone = phone.strip().replace(" ", "").replace("-", "")

    if phone.startswith("0") and len(phone) == 10:
        return f"+27{phone[1:]}"
    if phone.startswith("+27") and len(phone) == 12:
        return phone
    if phone.startswith("27") and len(phone) == 11:
        return f"+{phone}"

    return phone


def is_within_operating_hours(
    opening: time,
    closing: time,
    check_time: Optional[datetime] = None,
) -> bool:
    """Check if a given time falls within the clinic's operating hours"""
    if check_time is None:
        check_time = timezone.localtime()
    current = check_time.time()
    return opening <= current <= closing


def mask_id_number(id_number: str) -> str:
    """
    Mask an SA ID number for privacy
    Shows first 6 digits (date of birth) and last digit, hides the rest
    e.g 9001015009087 becomes 900101*****7
    """
    if len(id_number) != 13:
        return id_number
    return f"{id_number[:6]}{'*' * 6}{id_number[-1]}"


def mask_phone_number(phone: str) -> str:
    """
    Partially hide a phone number for display
    e.g 0821234567 becomes 082***4567
    """
    if len(phone) < 7:
        return phone
    return f"{phone[:3]}***{phone[-4:]}"
