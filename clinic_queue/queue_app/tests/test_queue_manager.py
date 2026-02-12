"""
Tests for the queue management service

These tests cover the core business logic: calling patients,
completing services, cancelling tickets, and handling no-shows
"""
import pytest
from unittest.mock import patch
from datetime import timedelta

from django.utils import timezone

from queue_app.models import Ticket
from queue_app.services.queue_manager import (
    call_next_patient,
    start_service,
    complete_service,
    cancel_ticket,
    mark_no_show,
    get_queue_status,
    get_daily_summary,
)
from queue_app.tests.factories import (
    ClinicFactory,
    ServiceTypeFactory,
    TicketFactory,
    UserFactory,
)


@pytest.mark.django_db
class TestCallNextPatient:
    """Tests for calling the next patient in the queue"""

    def setup_method(self):
        self.clinic = ClinicFactory()
        self.service_type = ServiceTypeFactory(code="GEN")
        self.staff = UserFactory(clinic=self.clinic, current_room="Room 1")

    @patch("queue_app.services.queue_manager.send_ticket_called_sms")
    @patch("queue_app.services.queue_manager.send_nearly_ready_sms")
    @patch("queue_app.services.queue_manager.send_position_update_sms")
    def test_call_next_returns_first_waiting_ticket(self, mock_pos, mock_ready, mock_called):
        t1 = TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
            issue_time=timezone.now() - timedelta(minutes=10),
        )
        t2 = TicketFactory(
            ticket_number="GEN-002",
            service_type=self.service_type,
            clinic=self.clinic,
            issue_time=timezone.now(),
        )

        result = call_next_patient(self.service_type, self.staff, self.clinic)

        assert result is not None
        assert result.pk == t1.pk
        assert result.status == Ticket.Status.CALLED
        assert result.called_time is not None
        assert result.served_by == self.staff

    @patch("queue_app.services.queue_manager.send_ticket_called_sms")
    @patch("queue_app.services.queue_manager.send_nearly_ready_sms")
    @patch("queue_app.services.queue_manager.send_position_update_sms")
    def test_call_next_returns_none_when_empty(self, mock_pos, mock_ready, mock_called):
        result = call_next_patient(self.service_type, self.staff, self.clinic)
        assert result is None

    @patch("queue_app.services.queue_manager.send_ticket_called_sms")
    @patch("queue_app.services.queue_manager.send_nearly_ready_sms")
    @patch("queue_app.services.queue_manager.send_position_update_sms")
    def test_priority_patients_go_first(self, mock_pos, mock_ready, mock_called):
        """Priority patients should be called before regular patients"""
        regular = TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
            is_priority=False,
            issue_time=timezone.now() - timedelta(minutes=30),
        )
        priority = TicketFactory(
            ticket_number="GEN-002",
            service_type=self.service_type,
            clinic=self.clinic,
            is_priority=True,
            issue_time=timezone.now(),
        )

        result = call_next_patient(self.service_type, self.staff, self.clinic)
        assert result.pk == priority.pk

    @patch("queue_app.services.queue_manager.send_ticket_called_sms")
    @patch("queue_app.services.queue_manager.send_nearly_ready_sms")
    @patch("queue_app.services.queue_manager.send_position_update_sms")
    def test_call_sends_sms(self, mock_pos, mock_ready, mock_called):
        TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
            patient_phone="0821234567",
        )

        call_next_patient(self.service_type, self.staff, self.clinic)
        mock_called.assert_called_once()


@pytest.mark.django_db
class TestStartService:
    """Tests for starting service on a called ticket"""

    def test_start_service_sets_status(self):
        ticket = TicketFactory(status=Ticket.Status.CALLED)
        result = start_service(ticket)

        assert result.status == Ticket.Status.SERVING
        assert result.service_start_time is not None

    def test_start_service_rejects_waiting_ticket(self):
        ticket = TicketFactory(status=Ticket.Status.WAITING)
        with pytest.raises(ValueError):
            start_service(ticket)


@pytest.mark.django_db
class TestCompleteService:
    """Tests for marking a ticket as completed"""

    def test_complete_sets_status_and_end_time(self):
        ticket = TicketFactory(
            status=Ticket.Status.SERVING,
            service_start_time=timezone.now() - timedelta(minutes=10),
        )
        result = complete_service(ticket)

        assert result.status == Ticket.Status.COMPLETED
        assert result.service_end_time is not None

    def test_complete_from_called_sets_start_time(self):
        """If we go straight from called to completed, start time should be set"""
        ticket = TicketFactory(
            status=Ticket.Status.CALLED,
            called_time=timezone.now() - timedelta(minutes=5),
        )
        result = complete_service(ticket)

        assert result.status == Ticket.Status.COMPLETED
        assert result.service_start_time is not None

    def test_complete_rejects_waiting_ticket(self):
        ticket = TicketFactory(status=Ticket.Status.WAITING)
        with pytest.raises(ValueError):
            complete_service(ticket)


@pytest.mark.django_db
class TestCancelTicket:
    """Tests for cancelling a ticket"""

    def test_cancel_sets_status(self):
        ticket = TicketFactory(status=Ticket.Status.WAITING)
        result = cancel_ticket(ticket)
        assert result.status == Ticket.Status.CANCELLED

    def test_cancel_rejects_completed_ticket(self):
        ticket = TicketFactory(status=Ticket.Status.COMPLETED)
        with pytest.raises(ValueError):
            cancel_ticket(ticket)


@pytest.mark.django_db
class TestMarkNoShow:
    """Tests for marking a patient as a no-show"""

    def test_no_show_from_called(self):
        ticket = TicketFactory(status=Ticket.Status.CALLED)
        result = mark_no_show(ticket)
        assert result.status == Ticket.Status.NO_SHOW

    def test_no_show_rejects_waiting(self):
        ticket = TicketFactory(status=Ticket.Status.WAITING)
        with pytest.raises(ValueError):
            mark_no_show(ticket)


@pytest.mark.django_db
class TestGetQueueStatus:
    """Tests for the queue status snapshot"""

    def test_queue_status_shows_waiting_count(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="CHR")

        for i in range(5):
            TicketFactory(
                ticket_number=f"CHR-{i:03d}",
                service_type=svc,
                clinic=clinic,
                status=Ticket.Status.WAITING,
            )

        status = get_queue_status(svc, clinic)
        assert status["waiting_count"] == 5

    def test_queue_status_shows_currently_serving(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="FAM")
        serving = TicketFactory(
            ticket_number="FAM-001",
            service_type=svc,
            clinic=clinic,
            status=Ticket.Status.SERVING,
        )

        status = get_queue_status(svc, clinic)
        assert status["currently_serving"] is not None
        assert status["currently_serving"].pk == serving.pk


@pytest.mark.django_db
class TestGetDailySummary:
    """Tests for the daily summary statistics"""

    def test_summary_counts_tickets(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="GEN")

        for i in range(3):
            TicketFactory(
                ticket_number=f"GEN-{i:03d}",
                service_type=svc,
                clinic=clinic,
                status=Ticket.Status.COMPLETED,
                called_time=timezone.now() - timedelta(minutes=10),
                service_start_time=timezone.now() - timedelta(minutes=8),
                service_end_time=timezone.now(),
            )

        TicketFactory(
            ticket_number="GEN-100",
            service_type=svc,
            clinic=clinic,
            status=Ticket.Status.CANCELLED,
        )

        summary = get_daily_summary(clinic)
        assert summary["total_checked_in"] == 4
        assert summary["completed"] == 3
        assert summary["cancelled"] == 1
