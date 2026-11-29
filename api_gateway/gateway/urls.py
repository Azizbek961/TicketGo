from django.http import JsonResponse
from django.urls import re_path
from .proxy_views import (
    BookingProxyView,
    EventProxyView,
    PaymentProxyView,
    UserProxyView,
)

def gateway_health(request):
    return JsonResponse({
        "status": "healthy",
        "service": "TicketGo API Gateway",
        "version": "1.0.0",
        "services_routed": ["user_service", "event_service", "booking_service", "payment_service"]
    })

urlpatterns = [
    re_path(r"^api/v1/health/?$", gateway_health, name="gateway-health"),
    re_path(r"^api/v1/auth/(?P<path>.*)$", UserProxyView.as_view(target_service_url="http://user_service:8001/api/v1/auth")),
    re_path(r"^api/v1/users/(?P<path>.*)$", UserProxyView.as_view(target_service_url="http://user_service:8001/api/v1/users")),
    re_path(r"^api/v1/events/(?P<path>.*)$", EventProxyView.as_view(target_service_url="http://event_service:8002/api/v1/events")),
    re_path(r"^api/v1/bookings/(?P<path>.*)$", BookingProxyView.as_view(target_service_url="http://booking_service:8003/api/v1/bookings")),
    re_path(r"^api/v1/tickets/(?P<path>.*)$", BookingProxyView.as_view(target_service_url="http://booking_service:8003/api/v1/tickets")),
    re_path(r"^api/v1/payments/(?P<path>.*)$", PaymentProxyView.as_view(target_service_url="http://payment_service:8004/api/v1/payments")),
]
