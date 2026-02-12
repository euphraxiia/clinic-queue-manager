"""
Shared pytest fixtures for the whole project
"""
import pytest

from queue_app.tests.factories import (
    ClinicFactory,
    ServiceTypeFactory,
    UserFactory,
)


@pytest.fixture
def clinic():
    """Create a test clinic"""
    return ClinicFactory()


@pytest.fixture
def general_service():
    """Create the General Consultation service type"""
    return ServiceTypeFactory(
        name="General Consultation",
        code="GEN",
        avg_service_time_minutes=15,
    )


@pytest.fixture
def chronic_service():
    """Create the Chronic Medication service type"""
    return ServiceTypeFactory(
        name="Chronic Medication Collection",
        code="CHR",
        avg_service_time_minutes=5,
    )


@pytest.fixture
def staff_user(clinic):
    """Create a logged-in staff member"""
    from accounts.models import User
    return UserFactory(
        staff_type=User.StaffType.NURSE,
        clinic=clinic,
        is_on_duty=True,
        current_room="Room 1",
    )


@pytest.fixture
def admin_user(clinic):
    """Create an admin user"""
    from accounts.models import User
    return UserFactory(
        staff_type=User.StaffType.ADMIN,
        clinic=clinic,
    )
