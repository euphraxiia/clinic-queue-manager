# Clinic Queue Manager

A Django web application for managing patient queues in South African public health clinics.

## The Problem

Anyone who has been to a public clinic in South Africa knows the drill. You arrive early, sometimes before the sun comes up, take a number, and then sit for hours without knowing when your turn is coming. There is no way to tell if you are next or if you have another two hours to go. People get frustrated, skip their appointments, or just give up and go home.

This system aims to fix that. Patients check in, get a ticket with an estimated wait time, and receive SMS updates as their turn gets closer. Staff get a simple dashboard to manage their queues. Admins get analytics to understand bottlenecks and improve service delivery.

## Key Features

- **Patient check-in** with ticket generation and SMS confirmation
- **Real-time queue display** board for waiting rooms (auto-refreshes)
- **SMS notifications** when patients are getting close to being called
- **Staff dashboard** for calling patients and managing queues
- **Admin dashboard** with daily stats, reports, and staff management
- **Priority handling** for elderly, disabled, and pregnant patients
- **Multiple service queues** running at the same time (general, chronic, family planning, immunisation, TB, HIV, antenatal, emergency)
- **Wait time estimation** based on queue length and average service times
- **REST API** for mobile apps and external displays
- **Responsive design** that works on phones, tablets, and desktops

## Screenshots

*Coming soon.*

## User Guide

### For Patients

1. Go to the check-in page (or ask at reception)
2. Enter your name, phone number, and choose a service
3. You will get a ticket number like **GEN-045**
4. Receive an SMS with your position and estimated wait time
5. When your turn is close, you will get another SMS
6. When called, go to the consultation room shown on your ticket

### For Staff (Nurses, Doctors)

1. Log in and select your service type and room number
2. Click **Call Next Patient** to call the next person in the queue
3. Click **Start Service** when the patient arrives at your room
4. Click **Mark Complete** when you are finished
5. If the patient does not pitch up, click **No Show**

### For Admins

1. Log in and navigate to the Admin Dashboard
2. View real-time queue status across all service types
3. Check staff on duty and their assigned queues
4. View daily, weekly, and monthly reports
5. Manage staff accounts and toggle duty status

## Technology Stack

- **Backend:** Django 4.2, Django REST Framework
- **Database:** PostgreSQL (SQLite for development)
- **Cache/Queue:** Redis, Celery
- **SMS:** Twilio or Africa's Talking
- **Frontend:** HTML, CSS (custom responsive), vanilla JavaScript
- **Deployment:** Docker, Gunicorn, Nginx, WhiteNoise

## Installation

### Prerequisites

- Python 3.10 or later
- PostgreSQL 14 or later (optional for development)
- Redis (optional, for caching and Celery)

### Setup

1. **Clone the repository:**

   ```bash
   git clone https://github.com/euphraxiia/clinic-queue-manager.git
   cd clinic-queue-manager
   ```

2. **Create a virtual environment:**

   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**

   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

5. **Run database migrations:**

   ```bash
   cd clinic_queue
   python manage.py migrate
   ```

6. **Load initial data** (service types and a sample clinic):

   ```bash
   python manage.py setup_initial_data
   ```

7. **Create a superuser:**

   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server:**

   ```bash
   python manage.py runserver
   ```

   Open [http://localhost:8000](http://localhost:8000) in your browser.

### Using Docker

```bash
docker-compose up --build
```

This starts PostgreSQL, Redis, the Django app, and Celery.

## Configuration

### Environment Variables

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Django secret key | `dev-key-change-in-production` |
| `DEBUG` | Debug mode | `False` |
| `DATABASE_URL` | Database connection string | SQLite |
| `REDIS_URL` | Redis connection string | (empty) |
| `SMS_BACKEND` | SMS backend (`console`, `twilio`, `africastalking`) | `console` |
| `TWILIO_ACCOUNT_SID` | Twilio account SID | (empty) |
| `TWILIO_AUTH_TOKEN` | Twilio auth token | (empty) |
| `TWILIO_PHONE_NUMBER` | Twilio sender number | (empty) |
| `AT_USERNAME` | Africa's Talking username | (empty) |
| `AT_API_KEY` | Africa's Talking API key | (empty) |

### SMS Gateway

For development, the default `console` backend just prints SMS messages to the terminal. To send real messages:

**Twilio:**
```
SMS_BACKEND=twilio
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE_NUMBER=+27xxxxxxxxx
```

**Africa's Talking:**
```
SMS_BACKEND=africastalking
AT_USERNAME=your_username
AT_API_KEY=your_api_key
```

## Service Types

The system comes pre-configured with these service queues:

| Code | Service | Avg Time | Priority |
|---|---|---|---|
| GEN | General Consultation | 15 min | Normal |
| CHR | Chronic Medication Collection | 5 min | Normal |
| FAM | Family Planning | 20 min | Normal |
| IMM | Child Immunisation | 10 min | Normal |
| TB | TB Treatment | 10 min | High |
| HIV | HIV Services | 25 min | High |
| ANC | Antenatal Care | 30 min | High |
| EMG | Emergency | 15 min | Urgent |

## API Endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/tickets/` | Create a new ticket | No |
| GET | `/api/tickets/{number}/` | Get ticket status | No |
| GET | `/api/queue/{code}/` | Get queue for a service | No |
| PUT | `/api/call/{service_id}/` | Call next patient | Yes |
| PUT | `/api/complete/{ticket_id}/` | Mark ticket as complete | Yes |
| GET | `/api/stats/today/` | Get today's statistics | No |

## Running Tests

```bash
cd clinic_queue
pytest
```

To run with coverage:

```bash
pytest --cov=queue_app --cov=accounts --cov-report=html
```

Open `htmlcov/index.html` to view the coverage report.

## Database Schema

### Core Models

- **Clinic** — clinic name, address, operating hours
- **ServiceType** — service types with codes and average service times
- **Ticket** — patient tickets tracking the full lifecycle from check-in to completion
- **QueueStats** — daily summary statistics per clinic and service type
- **Notification** — SMS message log for audit and debugging
- **User** — extended Django user with staff type, clinic assignment, and duty status

## Deployment

### Production Checklist

1. Set `DEBUG=False` in your `.env`
2. Set a strong `SECRET_KEY`
3. Configure PostgreSQL as your database
4. Set up Redis for caching and Celery
5. Configure your SMS gateway
6. Run `python manage.py collectstatic`
7. Set up Gunicorn as the WSGI server
8. Put Nginx in front as a reverse proxy
9. Set up SSL with Let's Encrypt
10. Configure database backups
11. Set up monitoring (Sentry or similar)

### Gunicorn

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

## Security

- Patient data is handled in line with POPIA (Protection of Personal Information Act)
- Role-based access control for staff and admin features
- CSRF protection on all forms (Django default)
- All queue operations are logged for audit purposes
- Patient ID numbers and phone numbers are masked on display
- SMS gateway credentials are stored in environment variables, not in code

## Future Enhancements

- Patient appointment booking system
- Recurring appointments for chronic patients
- Integration with electronic health records
- Multi-language support (English, Afrikaans, Zulu, Xhosa)
- Audio announcements for called tickets
- QR code on tickets for easy status checking
- Patient feedback collection after service
- Staff scheduling and rotation management
- Holiday and clinic closure management
- Offline ticket generation for when the internet goes down
- Mobile app for patients

## Contributing

Contributions are welcome. Please:

1. Fork the repository
2. Create a feature branch
3. Write tests for your changes
4. Make sure all existing tests pass
5. Submit a pull request with a clear description

## Licence

This project is licensed under the MIT Licence. See the [LICENSE](LICENSE) file for details.
