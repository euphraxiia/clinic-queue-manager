"""
Views for the queue system

Split into sections: patient-facing views, staff views, and admin views
We keep each view focused on one thing and under 50 lines where possible
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import User
from .forms import PatientCheckinForm, TicketStatusForm
from .models import Ticket, ServiceType, Clinic, QueueStats
from .services.ticket_generator import generate_ticket
from .services.queue_manager import (
    call_next_patient,
    start_service,
    complete_service,
    cancel_ticket,
    mark_no_show,
    get_queue_status,
    get_daily_summary,
)
from .services.sms_notifier import send_ticket_confirmation_sms
from .services.wait_estimator import calculate_wait_time_for_position

logger = logging.getLogger("queue_app")


# ---------------------------------------------------------------------------
# Helper checks
# ---------------------------------------------------------------------------

def is_staff_member(user) -> bool:
    """Check if the user is any kind of clinic staff"""
    return user.is_authenticated and user.staff_type != ""


def is_admin_user(user) -> bool:
    """Check if the user has admin access"""
    return user.is_superuser or user.staff_type == User.StaffType.ADMIN


# ---------------------------------------------------------------------------
# Patient-facing views (no login needed)
# ---------------------------------------------------------------------------

def home_view(request):
    """Landing page with links to check in or check status"""
    clinics = Clinic.objects.filter(is_active=True)
    return render(request, "queue/home.html", {"clinics": clinics})


def patient_checkin_view(request):
    """
    Where patients check in and get a ticket
    They fill in their name, phone, and pick a service
    """
    # Use the first active clinic if not specified
    clinic = Clinic.objects.filter(is_active=True).first()

    if request.method == "POST":
        form = PatientCheckinForm(request.POST)
        if form.is_valid():
            service_type = form.cleaned_data["service_type"]

            ticket = generate_ticket(
                service_type=service_type,
                clinic=clinic,
                patient_name=form.cleaned_data["patient_name"],
                patient_phone=form.cleaned_data.get("patient_phone", ""),
                patient_id_number=form.cleaned_data.get("patient_id_number", ""),
                reason_for_visit=form.cleaned_data.get("reason_for_visit", ""),
                is_priority=form.cleaned_data.get("is_priority", False),
            )

            # Work out the estimated wait
            wait = calculate_wait_time_for_position(
                service_type, ticket.position_in_queue
            )
            ticket.estimated_wait_minutes = wait
            ticket.save(update_fields=["estimated_wait_minutes"])

            # Send confirmation SMS if they gave us their number
            if ticket.patient_phone:
                send_ticket_confirmation_sms(ticket)

            return redirect("queue:ticket_display", ticket_uuid=ticket.uuid)
    else:
        form = PatientCheckinForm(initial={"clinic": clinic})

    return render(request, "queue/patient_checkin.html", {
        "form": form,
        "clinic": clinic,
    })


def ticket_display_view(request, ticket_uuid):
    """Show the patient their ticket details and current position"""
    ticket = get_object_or_404(Ticket, uuid=ticket_uuid)
    return render(request, "queue/ticket_display.html", {"ticket": ticket})


def ticket_status_view(request):
    """Let patients look up their ticket by number"""
    ticket = None
    form = TicketStatusForm()

    if request.method == "POST":
        form = TicketStatusForm(request.POST)
        if form.is_valid():
            number = form.cleaned_data["ticket_number"].upper().strip()
            try:
                ticket = Ticket.objects.get(
                    ticket_number=number,
                    issue_time__date=timezone.localdate(),
                )
            except Ticket.DoesNotExist:
                messages.error(request, "Ticket not found. Check the number and try again.")

    return render(request, "queue/ticket_status.html", {
        "form": form,
        "ticket": ticket,
    })


def queue_display_view(request):
    """
    The digital display board for the waiting room
    Shows the current ticket being served and the next few in line
    Auto-refreshes every 30 seconds
    """
    clinic = Clinic.objects.filter(is_active=True).first()
    service_types = ServiceType.objects.filter(is_active=True)

    queues = []
    for svc in service_types:
        status = get_queue_status(svc, clinic)
        queues.append(status)

    refresh_seconds = settings.QUEUE_SETTINGS.get("QUEUE_REFRESH_SECONDS", 30)

    return render(request, "queue/queue_display.html", {
        "queues": queues,
        "clinic": clinic,
        "refresh_seconds": refresh_seconds,
    })


# ---------------------------------------------------------------------------
# Staff views (login required)
# ---------------------------------------------------------------------------

@login_required
@user_passes_test(is_staff_member)
def staff_dashboard_view(request):
    """Main dashboard for clinic staff to manage their queue"""
    user = request.user
    clinic = user.clinic or Clinic.objects.filter(is_active=True).first()
    service_type = user.current_service_type

    queue_info = None
    if service_type:
        queue_info = get_queue_status(service_type, clinic)

    # Quick stats for today
    daily = get_daily_summary(clinic)

    service_types = ServiceType.objects.filter(is_active=True)

    return render(request, "queue/staff_dashboard.html", {
        "queue_info": queue_info,
        "daily_summary": daily,
        "service_types": service_types,
        "clinic": clinic,
    })


@login_required
@user_passes_test(is_staff_member)
@require_POST
def call_next_view(request):
    """Staff calls the next patient in their queue"""
    user = request.user
    clinic = user.clinic or Clinic.objects.filter(is_active=True).first()

    service_type_id = request.POST.get("service_type")
    service_type = get_object_or_404(ServiceType, pk=service_type_id)

    ticket = call_next_patient(service_type, user, clinic)

    if ticket:
        messages.success(
            request,
            f"Called ticket {ticket.ticket_number} — {ticket.patient_name}",
        )
    else:
        messages.info(request, "No patients waiting in this queue.")

    return redirect("queue:staff_dashboard")


@login_required
@user_passes_test(is_staff_member)
@require_POST
def start_service_view(request, ticket_id: int):
    """Mark a called patient as now being served"""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    try:
        start_service(ticket)
        messages.success(request, f"Started serving {ticket.ticket_number}.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("queue:staff_dashboard")


@login_required
@user_passes_test(is_staff_member)
@require_POST
def complete_service_view(request, ticket_id: int):
    """Mark a ticket as done"""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    try:
        complete_service(ticket)
        messages.success(request, f"Completed {ticket.ticket_number}.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("queue:staff_dashboard")


@login_required
@user_passes_test(is_staff_member)
@require_POST
def cancel_ticket_view(request, ticket_id: int):
    """Cancel a ticket"""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    try:
        cancel_ticket(ticket)
        messages.success(request, f"Cancelled {ticket.ticket_number}.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("queue:staff_dashboard")


@login_required
@user_passes_test(is_staff_member)
@require_POST
def no_show_view(request, ticket_id: int):
    """Mark a patient who did not pitch up"""
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    try:
        mark_no_show(ticket)
        messages.success(request, f"Marked {ticket.ticket_number} as no-show.")
    except ValueError as exc:
        messages.error(request, str(exc))
    return redirect("queue:staff_dashboard")


@login_required
@user_passes_test(is_staff_member)
@require_POST
def set_service_type_view(request):
    """Let staff choose which service queue they are working on"""
    service_type_id = request.POST.get("service_type")
    room = request.POST.get("room", "")

    if service_type_id:
        request.user.current_service_type_id = int(service_type_id)
        request.user.current_room = room
        request.user.is_on_duty = True
        request.user.save(
            update_fields=["current_service_type_id", "current_room", "is_on_duty"]
        )
        messages.success(request, "Service type updated.")
    return redirect("queue:staff_dashboard")


# ---------------------------------------------------------------------------
# Admin views
# ---------------------------------------------------------------------------

@login_required
@user_passes_test(is_admin_user)
def admin_dashboard_view(request):
    """
    The admin overview page showing stats across all service types,
    staff performance, and queue health
    """
    clinic = request.user.clinic or Clinic.objects.filter(is_active=True).first()
    service_types = ServiceType.objects.filter(is_active=True)

    # Build queue status for each service type
    queues = []
    for svc in service_types:
        queues.append(get_queue_status(svc, clinic))

    daily = get_daily_summary(clinic)

    # Staff on duty
    on_duty = User.objects.filter(
        is_on_duty=True,
        clinic=clinic,
    ).select_related("current_service_type")

    # Recent stats
    recent_stats = QueueStats.objects.filter(
        clinic=clinic,
        date__gte=timezone.localdate() - timedelta(days=7),
    ).order_by("-date")

    return render(request, "queue/admin_dashboard.html", {
        "queues": queues,
        "daily_summary": daily,
        "staff_on_duty": on_duty,
        "recent_stats": recent_stats,
        "clinic": clinic,
        "service_types": service_types,
    })


@login_required
@user_passes_test(is_admin_user)
def reports_view(request):
    """Weekly and monthly reporting page"""
    clinic = request.user.clinic or Clinic.objects.filter(is_active=True).first()
    today = timezone.localdate()

    # Last 30 days of stats
    stats = QueueStats.objects.filter(
        clinic=clinic,
        date__gte=today - timedelta(days=30),
    ).order_by("date")

    return render(request, "queue/reports.html", {
        "stats": stats,
        "clinic": clinic,
    })
