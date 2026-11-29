from django.urls import path
from .views import (
    TicketDetailView,
    TicketVerifyView,
    UserTicketListView,
)

urlpatterns = [
    path("", UserTicketListView.as_view(), name="ticket-list"),
    path("<uuid:pk>/", TicketDetailView.as_view(), name="ticket-detail"),
    path("verify/", TicketVerifyView.as_view(), name="ticket-verify"),
]
