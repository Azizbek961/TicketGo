from rest_framework import serializers
from .models import Event, Hall, Seat, Venue

try:
    from common.event_bus import event_bus, EVENT_EVENT_CREATED
except ImportError:
    event_bus = None
    EVENT_EVENT_CREATED = "event.created"


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Seat
        fields = [
            "id",
            "hall",
            "row_number",
            "seat_number",
            "seat_type",
            "price",
            "category",
        ]


class HallSerializer(serializers.ModelSerializer):
    seats = SeatSerializer(many=True, read_only=True)

    class Meta:
        model = Hall
        fields = [
            "id",
            "venue",
            "name",
            "total_seats",
            "seats",
        ]


class VenueSerializer(serializers.ModelSerializer):
    halls = HallSerializer(many=True, read_only=True)

    class Meta:
        model = Venue
        fields = [
            "id",
            "name",
            "address",
            "city",
            "description",
            "created_at",
            "halls",
        ]


class EventListSerializer(serializers.ModelSerializer):
    venue_name = serializers.CharField(source="venue.name", read_only=True)
    venue_city = serializers.CharField(source="venue.city", read_only=True)
    hall_name = serializers.CharField(source="hall.name", read_only=True)

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "category",
            "event_type",
            "venue",
            "venue_name",
            "venue_city",
            "hall",
            "hall_name",
            "event_date",
            "start_time",
            "end_time",
            "poster",
            "poster_url",
            "organizer_id",
            "status",
            "base_price",
            "is_featured",
            "created_at",
        ]


class EventDetailSerializer(serializers.ModelSerializer):
    venue = VenueSerializer(read_only=True)
    hall = HallSerializer(read_only=True)
    venue_id = serializers.PrimaryKeyRelatedField(
        queryset=Venue.objects.all(), source="venue", write_only=True
    )
    hall_id = serializers.PrimaryKeyRelatedField(
        queryset=Hall.objects.all(), source="hall", write_only=True
    )

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "category",
            "event_type",
            "venue",
            "venue_id",
            "hall",
            "hall_id",
            "event_date",
            "start_time",
            "end_time",
            "poster",
            "poster_url",
            "organizer_id",
            "status",
            "base_price",
            "is_featured",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        event = super().create(validated_data)
        if event_bus:
            event_bus.publish(
                EVENT_EVENT_CREATED,
                {
                    "event_id": str(event.id),
                    "title": event.title,
                    "category": event.category,
                    "event_date": str(event.event_date),
                    "start_time": str(event.start_time),
                    "venue_id": str(event.venue.id),
                    "hall_id": str(event.hall.id),
                    "base_price": str(event.base_price),
                    "organizer_id": str(event.organizer_id),
                }
            )
        return event
