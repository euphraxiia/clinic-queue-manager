"""URL patterns for the queue app (browser views)"""
from django.urls import path
from . import views

app_name = "queue"

urlpatterns = [
    # Patient-facing (no login)
    path("", views.home_view, name="home"),
    path("checkin/", views.patient_checkin_view, name="patient_checkin"),
    path("ticket/<uuid:ticket_uuid>/", views.ticket_display_view, name="ticket_display"),
    path("status/", views.ticket_status_view, name="ticket_status"),
    path("display/", views.queue_display_view, name="queue_display"),

    # Staff (login required)
    path("staff/dashboard/", views.staff_dashboard_view, name="staff_dashboard"),
    path("staff/call-next/", views.call_next_view, name="call_next"),
    path("staff/start/<int:ticket_id>/", views.start_service_view, name="start_service"),
    path("staff/complete/<int:ticket_id>/", views.complete_service_view, name="complete_service"),
    path("staff/cancel/<int:ticket_id>/", views.cancel_ticket_view, name="cancel_ticket"),
    path("staff/no-show/<int:ticket_id>/", views.no_show_view, name="no_show"),
    path("staff/set-service/", views.set_service_type_view, name="set_service_type"),

    # Admin
    path("admin-panel/dashboard/", views.admin_dashboard_view, name="admin_dashboard"),
    path("admin-panel/reports/", views.reports_view, name="reports"),
]
