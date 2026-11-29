from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/bookings/", include("bookings.urls_bookings")),
    path("api/v1/tickets/", include("bookings.urls_tickets")),
]
