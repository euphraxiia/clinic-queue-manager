"""
Factory classes for building test data

Using factory_boy keeps our test setup clean and readable
"""
import datetime
import factory
from django.utils import timezone

from accounts.models import User
from queue_app.models import Clinic, ServiceType, Ticket


class ClinicFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Clinic

    name = factory.Sequence(lambda n: f"Test Clinic {n}")
    address = "123 Test Street, Cape Town"
    province = "Western Cape"
    phone_number = "021 000 0000"
    opening_time = datetime.time(7, 30)
    closing_time = datetime.time(16, 0)
    avg_consultation_time = 15
    is_active = True


class ServiceTypeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ServiceType

    name = factory.Sequence(lambda n: f"Service {n}")
    code = factory.Sequence(lambda n: f"S{n:02d}")
    description = "Test service type"
    avg_service_time_minutes = 15
    priority_level = ServiceType.PriorityLevel.NORMAL
    colour_code = "#3B82F6"
    is_active = True


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    email = factory.LazyAttribute(lambda o: f"{o.username}@example.com")
    password = factory.PostGenerationMethodCall("set_password", "testpass123")
    staff_type = User.StaffType.NURSE
    is_active = True
    is_on_duty = True


class TicketFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Ticket

    ticket_number = factory.Sequence(lambda n: f"TST-{n:03d}")
    service_type = factory.SubFactory(ServiceTypeFactory)
    clinic = factory.SubFactory(ClinicFactory)
    patient_name = factory.Faker("name")
    patient_phone = "0821234567"
    status = Ticket.Status.WAITING
    position_in_queue = factory.Sequence(lambda n: n + 1)
    estimated_wait_minutes = 15
    issue_time = factory.LazyFunction(timezone.now)
