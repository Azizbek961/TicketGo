from django.conf import settings
from django.urls import path, re_path
from django.views.static import serve
from .views import (
    admin_dashboard_view,
    api_proxy_view,
    booking_confirm_view,
    event_detail_view,
    events_view,
    home_view,
    login_view,
    my_tickets_view,
    organizer_dashboard_view,
    payment_view,
    profile_view,
    register_view,
    seat_selection_view,
    ticket_detail_view,
)

urlpatterns = [
    re_path(r"^static/(?P<path>.*)$", serve, {"document_root": settings.STATICFILES_DIRS[0]}),
    re_path(r"^api/(?P<path>.*)$", api_proxy_view, name="api-proxy"),
    path("", home_view, name="home"),
    path("login/", login_view, name="login"),
    path("register/", register_view, name="register"),
    path("events/", events_view, name="events"),
    path("events/<uuid:event_id>/", event_detail_view, name="event-detail"),
    path("events/<uuid:event_id>/seats/", seat_selection_view, name="event-seats"),
    path("bookings/<uuid:booking_id>/confirm/", booking_confirm_view, name="booking-confirm"),
    path("bookings/<uuid:booking_id>/pay/", payment_view, name="booking-pay"),
    path("my-tickets/", my_tickets_view, name="my-tickets"),
    path("tickets/<uuid:ticket_id>/", ticket_detail_view, name="ticket-detail"),
    path("profile/", profile_view, name="profile"),
    path("organizer/", organizer_dashboard_view, name="organizer-dashboard"),
    path("admin-panel/", admin_dashboard_view, name="admin-dashboard"),
]
