"""API URL patterns"""
from django.urls import path
from . import api_views

urlpatterns = [
    path("tickets/", api_views.create_ticket_api, name="api_create_ticket"),
    path("tickets/<str:ticket_number>/", api_views.get_ticket_status_api, name="api_ticket_status"),
    path("queue/<str:service_code>/", api_views.get_queue_api, name="api_queue"),
    path("call/<int:service_type_id>/", api_views.call_next_api, name="api_call_next"),
    path("complete/<int:ticket_id>/", api_views.complete_ticket_api, name="api_complete"),
    path("stats/today/", api_views.today_stats_api, name="api_today_stats"),
]
