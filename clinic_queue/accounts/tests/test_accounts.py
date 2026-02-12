"""
Tests for the accounts app

Covers user creation, login, profile updates, and admin-only actions
"""
import pytest
from django.test import Client as TestClient
from django.urls import reverse

from accounts.models import User
from queue_app.tests.factories import ClinicFactory, UserFactory


@pytest.mark.django_db
class TestUserModel:
    """Tests for the custom user model"""

    def test_create_user(self):
        user = UserFactory(
            first_name="Naledi",
            last_name="Mokoena",
            staff_type=User.StaffType.NURSE,
        )
        assert user.pk is not None
        assert "Naledi" in str(user)

    def test_display_name_for_doctor(self):
        user = UserFactory(
            first_name="James",
            last_name="Nkosi",
            staff_type=User.StaffType.DOCTOR,
        )
        assert user.full_display_name == "Dr Nkosi"

    def test_display_name_for_nurse(self):
        user = UserFactory(
            first_name="Lindiwe",
            last_name="Zulu",
            staff_type=User.StaffType.NURSE,
        )
        assert user.full_display_name == "Sr Zulu"

    def test_display_name_for_receptionist(self):
        user = UserFactory(
            first_name="Thandi",
            last_name="Mthembu",
            staff_type=User.StaffType.RECEPTIONIST,
        )
        assert user.full_display_name == "Thandi Mthembu"


@pytest.mark.django_db
class TestLoginView:
    """Tests for the staff login page"""

    def setup_method(self):
        self.client = TestClient()

    def test_login_page_loads(self):
        response = self.client.get(reverse("accounts:login"))
        assert response.status_code == 200

    def test_valid_login(self):
        user = UserFactory()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": user.username, "password": "testpass123"},
        )
        assert response.status_code == 302

    def test_invalid_login(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "nobody", "password": "wrongpassword"},
        )
        assert response.status_code == 200


@pytest.mark.django_db
class TestProfileView:
    """Tests for the staff profile page"""

    def test_profile_requires_login(self):
        client = TestClient()
        response = client.get(reverse("accounts:profile"))
        assert response.status_code == 302

    def test_profile_loads_for_logged_in_user(self):
        client = TestClient()
        user = UserFactory()
        client.force_login(user)
        response = client.get(reverse("accounts:profile"))
        assert response.status_code == 200

    def test_profile_update(self):
        client = TestClient()
        user = UserFactory(first_name="Old")
        client.force_login(user)
        response = client.post(
            reverse("accounts:profile"),
            {
                "first_name": "New",
                "last_name": user.last_name,
                "email": user.email,
                "phone_number": "",
                "current_room": "",
            },
        )
        assert response.status_code == 302
        user.refresh_from_db()
        assert user.first_name == "New"


@pytest.mark.django_db
class TestStaffManagement:
    """Tests for admin staff management features"""

    def setup_method(self):
        self.client = TestClient()
        self.clinic = ClinicFactory()
        self.admin = UserFactory(
            staff_type=User.StaffType.ADMIN,
            clinic=self.clinic,
            is_superuser=False,
        )
        self.client.force_login(self.admin)

    def test_staff_list_loads(self):
        response = self.client.get(reverse("accounts:staff_list"))
        assert response.status_code == 200

    def test_non_admin_redirected(self):
        nurse = UserFactory(staff_type=User.StaffType.NURSE)
        client = TestClient()
        client.force_login(nurse)
        response = client.get(reverse("accounts:staff_list"))
        assert response.status_code == 302

    def test_toggle_duty_status(self):
        nurse = UserFactory(
            staff_type=User.StaffType.NURSE,
            clinic=self.clinic,
            is_on_duty=False,
        )
        response = self.client.post(
            reverse("accounts:toggle_duty", kwargs={"user_id": nurse.pk})
        )
        assert response.status_code == 302
        nurse.refresh_from_db()
        assert nurse.is_on_duty is True
