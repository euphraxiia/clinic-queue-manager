"""URL configuration for the clinic queue system"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("queue/", include("queue_app.urls")),
    path("api/", include("queue_app.api_urls")),
    path("", RedirectView.as_view(pattern_name="queue:home"), name="root"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
