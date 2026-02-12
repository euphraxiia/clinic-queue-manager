"""
Tests for the views

We test both the patient-facing views (no login needed) and the
staff views (which require authentication)
"""
import pytest
from django.test import Client as TestClient
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from queue_app.models import Ticket, ServiceType
from queue_app.tests.factories import (
    ClinicFactory,
    ServiceTypeFactory,
    TicketFactory,
    UserFactory,
)


@pytest.mark.django_db
class TestPatientViews:
    """Tests for the pages patients can see without logging in"""

    def setup_method(self):
        self.client = TestClient()
        self.clinic = ClinicFactory()
        self.service_type = ServiceTypeFactory(code="GEN")

    def test_home_page_loads(self):
        response = self.client.get(reverse("queue:home"))
        assert response.status_code == 200

    def test_checkin_page_loads(self):
        response = self.client.get(reverse("queue:patient_checkin"))
        assert response.status_code == 200

    def test_checkin_creates_ticket(self):
        response = self.client.post(
            reverse("queue:patient_checkin"),
            {
                "patient_name": "Sipho Dlamini",
                "patient_phone": "0821234567",
                "service_type": self.service_type.pk,
                "clinic": self.clinic.pk,
            },
        )
        assert response.status_code == 302
        assert Ticket.objects.filter(patient_name="Sipho Dlamini").exists()

    def test_ticket_display_page(self):
        ticket = TicketFactory(
            service_type=self.service_type,
            clinic=self.clinic,
        )
        response = self.client.get(
            reverse("queue:ticket_display", kwargs={"ticket_uuid": ticket.uuid})
        )
        assert response.status_code == 200
        assert ticket.ticket_number in response.content.decode()

    def test_ticket_status_lookup(self):
        ticket = TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
        )
        response = self.client.post(
            reverse("queue:ticket_status"),
            {"ticket_number": "GEN-001"},
        )
        assert response.status_code == 200
        assert "GEN-001" in response.content.decode()

    def test_ticket_status_not_found(self):
        response = self.client.post(
            reverse("queue:ticket_status"),
            {"ticket_number": "XXX-999"},
        )
        assert response.status_code == 200

    def test_queue_display_loads(self):
        response = self.client.get(reverse("queue:queue_display"))
        assert response.status_code == 200


@pytest.mark.django_db
class TestStaffViews:
    """Tests for the staff-only pages"""

    def setup_method(self):
        self.client = TestClient()
        self.clinic = ClinicFactory()
        self.service_type = ServiceTypeFactory(code="GEN")
        self.staff = UserFactory(
            clinic=self.clinic,
            staff_type=User.StaffType.NURSE,
            current_service_type=self.service_type,
            current_room="Room 1",
        )
        self.client.force_login(self.staff)

    def test_dashboard_loads(self):
        response = self.client.get(reverse("queue:staff_dashboard"))
        assert response.status_code == 200

    def test_dashboard_requires_login(self):
        anon = TestClient()
        response = anon.get(reverse("queue:staff_dashboard"))
        assert response.status_code == 302
        assert "login" in response.url

    def test_call_next_patient(self):
        TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
        )
        response = self.client.post(
            reverse("queue:call_next"),
            {"service_type": self.service_type.pk},
        )
        assert response.status_code == 302

        ticket = Ticket.objects.get(ticket_number="GEN-001")
        assert ticket.status == Ticket.Status.CALLED

    def test_complete_service(self):
        ticket = TicketFactory(
            service_type=self.service_type,
            clinic=self.clinic,
            status=Ticket.Status.SERVING,
            service_start_time=timezone.now(),
        )
        response = self.client.post(
            reverse("queue:complete_service", kwargs={"ticket_id": ticket.pk})
        )
        assert response.status_code == 302

        ticket.refresh_from_db()
        assert ticket.status == Ticket.Status.COMPLETED

    def test_cancel_ticket(self):
        ticket = TicketFactory(
            service_type=self.service_type,
            clinic=self.clinic,
        )
        response = self.client.post(
            reverse("queue:cancel_ticket", kwargs={"ticket_id": ticket.pk})
        )
        assert response.status_code == 302

        ticket.refresh_from_db()
        assert ticket.status == Ticket.Status.CANCELLED


@pytest.mark.django_db
class TestAdminViews:
    """Tests for the admin dashboard pages"""

    def setup_method(self):
        self.client = TestClient()
        self.clinic = ClinicFactory()
        self.admin_user = UserFactory(
            staff_type=User.StaffType.ADMIN,
            clinic=self.clinic,
        )
        self.client.force_login(self.admin_user)

    def test_admin_dashboard_loads(self):
        response = self.client.get(reverse("queue:admin_dashboard"))
        assert response.status_code == 200

    def test_reports_page_loads(self):
        response = self.client.get(reverse("queue:reports"))
        assert response.status_code == 200

    def test_non_admin_cannot_access_dashboard(self):
        nurse = UserFactory(
            staff_type=User.StaffType.NURSE,
            clinic=self.clinic,
        )
        client = TestClient()
        client.force_login(nurse)
        response = client.get(reverse("queue:admin_dashboard"))
        assert response.status_code == 302


@pytest.mark.django_db
class TestAPIEndpoints:
    """Tests for the REST API"""

    def setup_method(self):
        self.client = TestClient()
        self.clinic = ClinicFactory()
        self.service_type = ServiceTypeFactory(code="GEN")

    def test_create_ticket_api(self):
        response = self.client.post(
            "/api/tickets/",
            {
                "service_type": self.service_type.pk,
                "clinic": self.clinic.pk,
                "patient_name": "Test Patient",
                "patient_phone": "0821234567",
            },
            content_type="application/json",
        )
        assert response.status_code == 201
        assert "ticket_number" in response.json()

    def test_get_ticket_status_api(self):
        ticket = TicketFactory(
            ticket_number="GEN-001",
            service_type=self.service_type,
            clinic=self.clinic,
        )
        response = self.client.get(f"/api/tickets/GEN-001/")
        assert response.status_code == 200
        assert response.json()["ticket_number"] == "GEN-001"

    def test_get_queue_api(self):
        response = self.client.get(f"/api/queue/GEN/")
        assert response.status_code == 200

    def test_today_stats_api(self):
        response = self.client.get(f"/api/stats/today/?clinic={self.clinic.pk}")
        assert response.status_code == 200
