from datetime import date
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Event, Hall, Seat, Venue
from .serializers import (
    EventDetailSerializer,
    EventListSerializer,
    HallSerializer,
    SeatSerializer,
    VenueSerializer,
)


class EventListView(generics.ListCreateAPIView):
    serializer_class = EventListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Event.objects.filter(status=Event.Status.PUBLISHED).select_related("venue", "hall")
        
        category = self.request.query_params.get("category")
        city = self.request.query_params.get("city")
        date_param = self.request.query_params.get("date")
        search = self.request.query_params.get("search")
        organizer_id = self.request.query_params.get("organizer_id")

        if category:
            queryset = queryset.filter(category=category.lower())
        if city:
            queryset = queryset.filter(venue__city__iexact=city)
        if date_param:
            queryset = queryset.filter(event_date=date_param)
        if organizer_id:
            queryset = Event.objects.filter(organizer_id=organizer_id).select_related("venue", "hall")
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(venue__name__icontains=search) |
                Q(venue__city__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        # Allow creating event with organizer_id provided in data or headers
        organizer_id = self.request.data.get("organizer_id")
        serializer.save(organizer_id=organizer_id)


class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Event.objects.all().select_related("venue", "hall")
    serializer_class = EventDetailSerializer
    permission_classes = [permissions.AllowAny]


class UpcomingEventsView(generics.ListAPIView):
    serializer_class = EventListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        today = date.today()
        return Event.objects.filter(
            status=Event.Status.PUBLISHED,
            event_date__gte=today
        ).order_by("event_date", "start_time")[:10]


class PopularEventsView(generics.ListAPIView):
    serializer_class = EventListSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return Event.objects.filter(
            status=Event.Status.PUBLISHED,
            is_featured=True
        ).order_by("-created_at")[:8]


class VenueListCreateView(generics.ListCreateAPIView):
    queryset = Venue.objects.all().prefetch_related("halls")
    serializer_class = VenueSerializer
    permission_classes = [permissions.AllowAny]


class VenueDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Venue.objects.all().prefetch_related("halls")
    serializer_class = VenueSerializer
    permission_classes = [permissions.AllowAny]


class HallListCreateView(generics.ListCreateAPIView):
    queryset = Hall.objects.all()
    serializer_class = HallSerializer
    permission_classes = [permissions.AllowAny]


class HallSeatLayoutView(APIView):
    """
    Returns the visual layout of seats for a given hall and event,
    organizing seats by rows and calculating seat categories and pricing.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, hall_id):
        try:
            hall = Hall.objects.get(id=hall_id)
        except Hall.DoesNotExist:
            return Response({"error": "Hall not found."}, status=status.HTTP_404_NOT_FOUND)

        seats = list(Seat.objects.filter(hall=hall))
        def sort_key(s):
            try:
                row_val = (0, int(s.row_number))
            except ValueError:
                row_val = (1, s.row_number)
            return (row_val, s.seat_number)
        seats.sort(key=sort_key)
        serializer = SeatSerializer(seats, many=True)

        # Structure by rows
        rows_layout = {}
        for s in serializer.data:
            row = s["row_number"]
            if row not in rows_layout:
                rows_layout[row] = []
            rows_layout[row].append(s)

        return Response({
            "hall_id": str(hall.id),
            "hall_name": hall.name,
            "venue_name": hall.venue.name,
            "total_seats": hall.total_seats,
            "rows": rows_layout,
            "seats": serializer.data,
        })


class SeedHallSeatsView(APIView):
    """
    Convenience endpoint for organizers/admins to automatically generate standard seating for a hall.
    Creates rows A to J with 12 seats each (VIP front rows, Standard middle, Economy rear).
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request, hall_id):
        try:
            hall = Hall.objects.get(id=hall_id)
        except Hall.DoesNotExist:
            return Response({"error": "Hall not found."}, status=status.HTTP_404_NOT_FOUND)

        rows = request.data.get("rows", ["A", "B", "C", "D", "E", "F", "G", "H"])
        seats_per_row = int(request.data.get("seats_per_row", 12))
        base_price = float(request.data.get("base_price", 50000.00))

        created_seats = []
        for row in rows:
            for num in range(1, seats_per_row + 1):
                if row in ["A", "B"]:
                    seat_type = Seat.SeatType.VIP
                    price = base_price * 1.5
                    cat = "VIP"
                elif row in ["G", "H", "I", "J"]:
                    seat_type = Seat.SeatType.ECONOMY
                    price = base_price * 0.8
                    cat = "Economy"
                else:
                    seat_type = Seat.SeatType.STANDARD
                    price = base_price
                    cat = "Standard"

                seat, _ = Seat.objects.update_or_create(
                    hall=hall,
                    row_number=row,
                    seat_number=num,
                    defaults={
                        "seat_type": seat_type,
                        "price": price,
                        "category": cat,
                    }
                )
                created_seats.append(seat)

        hall.total_seats = len(created_seats)
        hall.save(update_fields=["total_seats"])

        return Response({
            "message": f"Successfully configured {len(created_seats)} seats for hall {hall.name}.",
            "total_seats": hall.total_seats
        }, status=status.HTTP_201_CREATED)
