from rest_framework import serializers
from .models import Booking, ReservedSeat, Ticket


class ReservedSeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReservedSeat
        fields = [
            "id",
            "seat_id",
            "row_number",
            "seat_number",
            "seat_type",
            "price",
            "status",
            "expires_at",
        ]


class BookingSerializer(serializers.ModelSerializer):
    reserved_seats = ReservedSeatSerializer(many=True, read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "user_id",
            "event_id",
            "total_price",
            "booking_status",
            "expires_at",
            "is_expired",
            "created_at",
            "updated_at",
            "reserved_seats",
        ]


class SeatInputSerializer(serializers.Serializer):
    seat_id = serializers.UUIDField()
    row_number = serializers.CharField(max_length=10)
    seat_number = serializers.IntegerField()
    seat_type = serializers.CharField(max_length=50, default="Standard")
    price = serializers.DecimalField(max_digits=12, decimal_places=2)


class CreateReservationSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    event_id = serializers.UUIDField()
    seats = SeatInputSerializer(many=True)


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = [
            "id",
            "booking",
            "ticket_number",
            "user_id",
            "event_id",
            "seat_id",
            "row_number",
            "seat_number",
            "seat_type",
            "price",
            "qr_code_image",
            "qr_code_data",
            "is_used",
            "used_at",
            "created_at",
        ]


class TicketVerifySerializer(serializers.Serializer):
    ticket_number = serializers.CharField(max_length=64)
    event_id = serializers.UUIDField(required=False)
