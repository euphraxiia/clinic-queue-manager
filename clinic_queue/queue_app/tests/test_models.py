"""
Tests for the database models

We check that models save correctly, that properties return the
right values, and that string representations are sensible
"""
import datetime
import pytest
from datetime import timedelta
from django.utils import timezone

from queue_app.models import Clinic, ServiceType, Ticket, QueueStats, Notification
from queue_app.tests.factories import (
    ClinicFactory,
    ServiceTypeFactory,
    TicketFactory,
    UserFactory,
)


@pytest.mark.django_db
class TestClinicModel:
    """Tests for the Clinic model"""

    def test_create_clinic(self):
        clinic = ClinicFactory(name="Groote Schuur")
        assert clinic.pk is not None
        assert str(clinic) == "Groote Schuur"

    def test_clinic_is_open_during_hours(self):
        clinic = ClinicFactory(
            opening_time=datetime.time(0, 0),
            closing_time=datetime.time(23, 59),
        )
        assert clinic.is_open is True

    def test_clinic_is_closed_outside_hours(self):
        # Set opening hours to a time that has already passed today
        clinic = ClinicFactory(
            opening_time=datetime.time(0, 1),
            closing_time=datetime.time(0, 2),
        )
        # This might be flaky at midnight, but good enough for unit tests
        now = timezone.localtime().time()
        if now.hour > 0 or now.minute > 2:
            assert clinic.is_open is False


@pytest.mark.django_db
class TestServiceTypeModel:
    """Tests for the ServiceType model"""

    def test_create_service_type(self):
        svc = ServiceTypeFactory(name="General Consultation", code="GEN")
        assert svc.pk is not None
        assert str(svc) == "General Consultation (GEN)"

    def test_service_type_ordering(self):
        """Higher priority services should come first"""
        low = ServiceTypeFactory(
            code="LOW",
            priority_level=ServiceType.PriorityLevel.LOW,
        )
        high = ServiceTypeFactory(
            code="HI",
            priority_level=ServiceType.PriorityLevel.HIGH,
        )
        result = list(ServiceType.objects.all())
        assert result.index(high) < result.index(low)


@pytest.mark.django_db
class TestTicketModel:
    """Tests for the Ticket model"""

    def test_create_ticket(self):
        ticket = TicketFactory(
            ticket_number="GEN-001",
            patient_name="Thabo Mokoena",
        )
        assert ticket.pk is not None
        assert "GEN-001" in str(ticket)
        assert "Thabo Mokoena" in str(ticket)

    def test_ticket_wait_time_while_waiting(self):
        """The wait time property should reflect time spent waiting"""
        ticket = TicketFactory(
            issue_time=timezone.now() - timedelta(minutes=30),
            status=Ticket.Status.WAITING,
        )
        # Should be roughly 30 minutes (give or take a few seconds)
        assert 29 <= ticket.wait_time_so_far <= 31

    def test_ticket_wait_time_after_called(self):
        """Once called, wait time should be frozen at the point of calling"""
        issue = timezone.now() - timedelta(minutes=45)
        called = issue + timedelta(minutes=20)
        ticket = TicketFactory(
            issue_time=issue,
            called_time=called,
            status=Ticket.Status.CALLED,
        )
        assert ticket.wait_time_so_far == 20

    def test_ticket_service_duration(self):
        """Check that service duration calculates correctly"""
        start = timezone.now() - timedelta(minutes=10)
        end = timezone.now()
        ticket = TicketFactory(
            service_start_time=start,
            service_end_time=end,
            status=Ticket.Status.COMPLETED,
        )
        assert 9 <= ticket.service_duration <= 11

    def test_ticket_is_active_for_waiting(self):
        ticket = TicketFactory(status=Ticket.Status.WAITING)
        assert ticket.is_active is True

    def test_ticket_is_active_for_completed(self):
        ticket = TicketFactory(status=Ticket.Status.COMPLETED)
        assert ticket.is_active is False

    def test_ticket_is_active_for_cancelled(self):
        ticket = TicketFactory(status=Ticket.Status.CANCELLED)
        assert ticket.is_active is False

    def test_ticket_uuid_is_set(self):
        ticket = TicketFactory()
        assert ticket.uuid is not None


@pytest.mark.django_db
class TestQueueStatsModel:
    """Tests for the QueueStats model"""

    def test_create_stats(self):
        clinic = ClinicFactory()
        stats = QueueStats.objects.create(
            clinic=clinic,
            date=timezone.localdate(),
            total_patients=50,
            patients_completed=45,
            avg_wait_time=25.5,
        )
        assert stats.pk is not None
        assert clinic.name in str(stats)


@pytest.mark.django_db
class TestNotificationModel:
    """Tests for the Notification model"""

    def test_create_notification(self):
        ticket = TicketFactory()
        notif = Notification.objects.create(
            ticket=ticket,
            message="Your ticket is GEN-001",
            phone_number="0821234567",
            status=Notification.DeliveryStatus.SENT,
        )
        assert notif.pk is not None
        assert "0821234567" in str(notif)
