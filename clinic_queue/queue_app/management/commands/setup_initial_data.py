"""
Management command to load initial service types and a sample clinic

Run with: python manage.py setup_initial_data
"""
from django.core.management.base import BaseCommand

from queue_app.models import Clinic, ServiceType


SERVICE_TYPES = [
    {
        "name": "General Consultation",
        "code": "GEN",
        "description": "General doctor consultation for common ailments",
        "avg_service_time_minutes": 15,
        "priority_level": 2,
        "colour_code": "#3B82F6",
    },
    {
        "name": "Chronic Medication Collection",
        "code": "CHR",
        "description": "Collecting repeat prescriptions for chronic conditions",
        "avg_service_time_minutes": 5,
        "priority_level": 2,
        "colour_code": "#10B981",
    },
    {
        "name": "Family Planning",
        "code": "FAM",
        "description": "Contraception and family planning services",
        "avg_service_time_minutes": 20,
        "priority_level": 2,
        "colour_code": "#F59E0B",
    },
    {
        "name": "Child Immunisation",
        "code": "IMM",
        "description": "Vaccinations for children as per the EPI schedule",
        "avg_service_time_minutes": 10,
        "priority_level": 2,
        "colour_code": "#8B5CF6",
    },
    {
        "name": "TB Treatment",
        "code": "TB",
        "description": "TB screening, testing, and DOTS treatment",
        "avg_service_time_minutes": 10,
        "priority_level": 3,
        "colour_code": "#EF4444",
    },
    {
        "name": "HIV Services",
        "code": "HIV",
        "description": "HIV testing, counselling, and ARV collection",
        "avg_service_time_minutes": 25,
        "priority_level": 3,
        "colour_code": "#EC4899",
    },
    {
        "name": "Antenatal Care",
        "code": "ANC",
        "description": "Pregnancy check-ups and antenatal services",
        "avg_service_time_minutes": 30,
        "priority_level": 3,
        "colour_code": "#06B6D4",
    },
    {
        "name": "Emergency",
        "code": "EMG",
        "description": "Urgent cases that need immediate attention",
        "avg_service_time_minutes": 15,
        "priority_level": 4,
        "colour_code": "#DC2626",
    },
]

SAMPLE_CLINIC = {
    "name": "Khayelitsha Community Health Centre",
    "address": "Walter Sisulu Road, Khayelitsha, Cape Town, 7784",
    "province": "Western Cape",
    "phone_number": "021 360 5200",
    "opening_time": "07:30",
    "closing_time": "16:00",
    "avg_consultation_time": 15,
}


class Command(BaseCommand):
    help = "Load initial service types and a sample clinic into the database"

    def handle(self, *args, **options):
        # Create service types
        created_count = 0
        for svc_data in SERVICE_TYPES:
            _, created = ServiceType.objects.get_or_create(
                code=svc_data["code"],
                defaults=svc_data,
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"Service types: {created_count} created, "
                               f"{len(SERVICE_TYPES) - created_count} already existed")
        )

        # Create sample clinic
        clinic, created = Clinic.objects.get_or_create(
            name=SAMPLE_CLINIC["name"],
            defaults=SAMPLE_CLINIC,
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created clinic: {clinic.name}"))
        else:
            self.stdout.write(f"Clinic already exists: {clinic.name}")

        self.stdout.write(self.style.SUCCESS("Initial data setup complete"))
