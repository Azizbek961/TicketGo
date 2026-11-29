from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Ticket
from .serializers import (
    BookingSerializer,
    CreateReservationSerializer,
    TicketSerializer,
    TicketVerifySerializer,
)
from .services import BookingService


class CreateReservationView(APIView):
    """
    Temporarily locks seats in Redis and reserves them atomically in DB for 10 minutes.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = CreateReservationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_id = serializer.validated_data["user_id"]
        event_id = serializer.validated_data["event_id"]
        seats_data = serializer.validated_data["seats"]

        try:
            booking = BookingService.reserve_seats(
                user_id=user_id,
                event_id=event_id,
                seats_data=seats_data,
                expiration_minutes=10,
            )
            return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except Exception as e:
            return Response({"error": f"Reservation failed: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class BookingDetailView(generics.RetrieveAPIView):
    queryset = Booking.objects.all().prefetch_related("reserved_seats")
    serializer_class = BookingSerializer
    permission_classes = [permissions.AllowAny]


class UserBookingListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        user_id = self.request.query_params.get("user_id")
        if user_id:
            return Booking.objects.filter(user_id=user_id).prefetch_related("reserved_seats")
        return Booking.objects.all().prefetch_related("reserved_seats")[:50]


class CancelBookingView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        user_id = request.data.get("user_id")
        try:
            booking = BookingService.cancel_booking(booking_id=pk, user_id=user_id)
            return Response(BookingSerializer(booking).data, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class EventSeatAvailabilityView(APIView):
    """
    Real-time seat status for interactive seat selection map.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, event_id):
        data = BookingService.get_seat_availability(event_id)
        return Response(data, status=status.HTTP_200_OK)


class ConfirmBookingInternalView(APIView):
    """
    Service-to-service callback endpoint called upon payment success.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request, pk):
        payment_id = request.data.get("payment_id")
        try:
            booking = BookingService.confirm_booking(booking_id=pk, payment_id=payment_id)
            return Response(BookingSerializer(booking).data, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ReleaseExpiredBookingsView(APIView):
    """
    Explicit trigger to release expired reservations.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        count = BookingService.release_expired_bookings()
        return Response({"message": f"Successfully released {count} expired bookings."})


class UserTicketListView(generics.ListAPIView):
    serializer_class = TicketSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        user_id = self.request.query_params.get("user_id")
        booking_id = self.request.query_params.get("booking_id")
        queryset = Ticket.objects.all()
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if booking_id:
            queryset = queryset.filter(booking_id=booking_id)
        return queryset


class TicketDetailView(generics.RetrieveAPIView):
    queryset = Ticket.objects.all()
    serializer_class = TicketSerializer
    permission_classes = [permissions.AllowAny]


class TicketVerifyView(APIView):
    """
    Validates ticket QR code at event venue entrance.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = TicketVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket_number = serializer.validated_data["ticket_number"]

        try:
            ticket = Ticket.objects.get(ticket_number=ticket_number)
            if ticket.is_used:
                return Response({
                    "valid": False,
                    "message": f"Ticket already used at {ticket.used_at}.",
                    "ticket": TicketSerializer(ticket).data
                }, status=status.HTTP_400_BAD_REQUEST)

            ticket.is_used = True
            ticket.used_at = timezone.now()
            ticket.save(update_fields=["is_used", "used_at"])

            return Response({
                "valid": True,
                "message": "Ticket verified successfully. Access granted.",
                "ticket": TicketSerializer(ticket).data
            }, status=status.HTTP_200_OK)
        except Ticket.DoesNotExist:
            return Response({
                "valid": False,
                "message": "Invalid ticket number. Ticket not found."
            }, status=status.HTTP_404_NOT_FOUND)
