from django.urls import path
from .views import (
    EventDetailView,
    EventListView,
    HallListCreateView,
    HallSeatLayoutView,
    PopularEventsView,
    SeedHallSeatsView,
    UpcomingEventsView,
    VenueDetailView,
    VenueListCreateView,
)

urlpatterns = [
    # Events
    path("", EventListView.as_view(), name="event-list-create"),
    path("upcoming/", UpcomingEventsView.as_view(), name="event-upcoming"),
    path("popular/", PopularEventsView.as_view(), name="event-popular"),
    path("<uuid:pk>/", EventDetailView.as_view(), name="event-detail"),

    # Venues & Halls
    path("venues/", VenueListCreateView.as_view(), name="venue-list-create"),
    path("venues/<uuid:pk>/", VenueDetailView.as_view(), name="venue-detail"),
    path("halls/", HallListCreateView.as_view(), name="hall-list-create"),
    path("halls/<uuid:hall_id>/seats/", HallSeatLayoutView.as_view(), name="hall-seats-layout"),
    path("halls/<uuid:hall_id>/seed-seats/", SeedHallSeatsView.as_view(), name="hall-seed-seats"),
]
