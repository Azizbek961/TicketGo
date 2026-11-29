from django.urls import path
from .views import (
    BookingDetailView,
    CancelBookingView,
    ConfirmBookingInternalView,
    CreateReservationView,
    EventSeatAvailabilityView,
    ReleaseExpiredBookingsView,
    UserBookingListView,
)

urlpatterns = [
    path("", CreateReservationView.as_view(), name="booking-create"),
    path("list/", UserBookingListView.as_view(), name="booking-list"),
    path("<uuid:pk>/", BookingDetailView.as_view(), name="booking-detail"),
    path("<uuid:pk>/cancel/", CancelBookingView.as_view(), name="booking-cancel"),
    path("<uuid:pk>/confirm/", ConfirmBookingInternalView.as_view(), name="booking-confirm-internal"),
    path("availability/<uuid:event_id>/", EventSeatAvailabilityView.as_view(), name="booking-availability"),
    path("cleanup-expired/", ReleaseExpiredBookingsView.as_view(), name="booking-cleanup-expired"),
]
