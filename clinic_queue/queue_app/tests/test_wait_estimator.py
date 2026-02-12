"""
Tests for the wait time estimation service

We check that the estimates make sense for different scenarios:
empty queues, busy queues, and when someone is currently being served
"""
import pytest
from datetime import timedelta
from unittest.mock import patch

from django.utils import timezone

from queue_app.models import Ticket
from queue_app.services.wait_estimator import (
    calculate_wait_time,
    calculate_wait_time_for_position,
    count_tickets_ahead,
    update_all_wait_times,
)
from queue_app.tests.factories import (
    ClinicFactory,
    ServiceTypeFactory,
    TicketFactory,
)


@pytest.mark.django_db
class TestCalculateWaitTime:
    """Tests for the wait time calculation"""

    def setup_method(self):
        self.clinic = ClinicFactory()
        self.service_type = ServiceTypeFactory(
            code="GEN",
            avg_service_time_minutes=15,
        )

    def test_no_one_ahead_means_zero_wait(self):
        """If no one is waiting ahead, the wait should be minimal"""
        ticket = TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
        )
        wait = calculate_wait_time(ticket)
        assert wait == 0

    def test_wait_increases_with_queue_length(self):
        """More people ahead means a longer wait"""
        # Put 3 people ahead
        for i in range(3):
            TicketFactory(
                ticket_number=f"GEN-{i:03d}",
                service_type=self.service_type,
                clinic=self.clinic,
                issue_time=timezone.now() - timedelta(minutes=30 - i),
            )

        # Our patient joins at the back
        ticket = TicketFactory(
            ticket_number="GEN-010",
            service_type=self.service_type,
            clinic=self.clinic,
            issue_time=timezone.now(),
        )

        wait = calculate_wait_time(ticket)
        # 3 people x 15 min each = 45 min, plus 10% buffer = ~49 min
        assert wait >= 45
        assert wait <= 55

    def test_accounts_for_currently_serving(self):
        """
        If someone is being served, we should subtract the time
        already spent from the estimated remaining time
        """
        # One person being served, started 10 minutes ago
        TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
            status=Ticket.Status.SERVING,
            service_start_time=timezone.now() - timedelta(minutes=10),
            issue_time=timezone.now() - timedelta(minutes=20),
        )

        # Our patient is next
        ticket = TicketFactory(
            ticket_number="GEN-002",
            service_type=self.service_type,
            clinic=self.clinic,
            issue_time=timezone.now(),
        )

        wait = calculate_wait_time(ticket)
        # Current person has about 5 min left (15 - 10), plus buffer
        assert wait >= 4
        assert wait <= 10


@pytest.mark.django_db
class TestCalculateWaitTimeForPosition:
    """Tests for position-based wait time estimation"""

    def test_position_one(self):
        svc = ServiceTypeFactory(code="CHR", avg_service_time_minutes=5)
        wait = calculate_wait_time_for_position(svc, 1)
        # 1 x 5 min + 10% buffer = about 5-6 min
        assert 5 <= wait <= 6

    def test_position_ten(self):
        svc = ServiceTypeFactory(code="CHR", avg_service_time_minutes=5)
        wait = calculate_wait_time_for_position(svc, 10)
        # 10 x 5 = 50, plus 10% = 55
        assert wait == 55


@pytest.mark.django_db
class TestCountTicketsAhead:
    """Tests for counting people in the queue ahead of a patient"""

    def test_counts_only_earlier_tickets(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="GEN")

        for i in range(5):
            TicketFactory(
                ticket_number=f"GEN-{i:03d}",
                service_type=svc,
                clinic=clinic,
                issue_time=timezone.now() - timedelta(minutes=30 - i),
            )

        # Our patient arrives after everyone
        ticket = TicketFactory(
            ticket_number="GEN-010",
            service_type=svc,
            clinic=clinic,
            issue_time=timezone.now(),
        )

        count = count_tickets_ahead(ticket)
        assert count == 5

    def test_does_not_count_completed_tickets(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="GEN")

        TicketFactory(
            ticket_number="GEN-001",
            service_type=svc,
            clinic=clinic,
            status=Ticket.Status.COMPLETED,
            issue_time=timezone.now() - timedelta(minutes=30),
        )

        ticket = TicketFactory(
            ticket_number="GEN-010",
            service_type=svc,
            clinic=clinic,
            issue_time=timezone.now(),
        )

        count = count_tickets_ahead(ticket)
        assert count == 0


@pytest.mark.django_db
class TestUpdateAllWaitTimes:
    """Tests for bulk wait time recalculation"""

    def test_updates_positions_in_order(self):
        clinic = ClinicFactory()
        svc = ServiceTypeFactory(code="GEN")

        tickets = []
        for i in range(3):
            t = TicketFactory(
                ticket_number=f"GEN-{i:03d}",
                service_type=svc,
                clinic=clinic,
                issue_time=timezone.now() - timedelta(minutes=30 - (i * 10)),
            )
            tickets.append(t)

        update_all_wait_times(svc, clinic)

        # Refresh from database
        for t in tickets:
            t.refresh_from_db()

        assert tickets[0].position_in_queue == 1
        assert tickets[1].position_in_queue == 2
        assert tickets[2].position_in_queue == 3
