"""Custom template tags and filters for queue display templates"""
from django import template

from queue_app.utils.helpers import format_minutes, mask_phone_number, mask_id_number

register = template.Library()


@register.filter
def wait_display(minutes):
    """Show wait time in a friendly format"""
    try:
        return format_minutes(int(minutes))
    except (ValueError, TypeError):
        return "Unknown"


@register.filter
def mask_phone(phone):
    """Hide part of a phone number for privacy"""
    return mask_phone_number(str(phone))


@register.filter
def mask_id(id_number):
    """Hide part of an ID number for privacy"""
    return mask_id_number(str(id_number))


@register.filter
def status_badge_class(status):
    """Return the CSS class for a ticket status badge"""
    classes = {
        "waiting": "badge-waiting",
        "called": "badge-called",
        "serving": "badge-serving",
        "completed": "badge-completed",
        "cancelled": "badge-cancelled",
        "no_show": "badge-noshow",
    }
    return classes.get(status, "badge-secondary")


@register.simple_tag
def queue_position_text(position):
    """Return ordinal text like '1st', '2nd', '3rd'"""
    position = int(position)
    if 11 <= position % 100 <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(position % 10, "th")
    return f"{position}{suffix}"


@register.filter
def ordinal(position):
    """Return ordinal text like '1st', '2nd', '3rd' (filter version)"""
    try:
        position = int(position)
    except (ValueError, TypeError):
        return position
    if 11 <= position % 100 <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(position % 10, "th")
    return f"{position}{suffix}"
