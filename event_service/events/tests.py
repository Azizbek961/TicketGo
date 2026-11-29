import uuid
from datetime import date, time
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from events.models import Event, Hall, Seat, Venue


class EventServiceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.venue = Venue.objects.create(
            name="Humo Arena",
            address="Beshyog'och Street",
            city="Tashkent",
            description="Largest multi-functional indoor arena in Uzbekistan."
        )
        self.hall = Hall.objects.create(
            venue=self.venue,
            name="Main Concert Arena",
            total_seats=100
        )
        # Create test seats
        self.seat_vip = Seat.objects.create(
            hall=self.hall,
            row_number="A",
            seat_number=1,
            seat_type=Seat.SeatType.VIP,
            price=150000.00,
            category="VIP"
        )
        self.seat_std = Seat.objects.create(
            hall=self.hall,
            row_number="B",
            seat_number=1,
            seat_type=Seat.SeatType.STANDARD,
            price=80000.00,
            category="Standard"
        )
        self.organizer_id = uuid.uuid4()
        self.event = Event.objects.create(
            title="Sanam Galdimu Live in Concert",
            description="Grand live performance at Humo Arena.",
            category=Event.Category.CONCERT,
            event_type=Event.EventType.SINGLE,
            venue=self.venue,
            hall=self.hall,
            event_date=date(2026, 12, 31),
            start_time=time(19, 0),
            end_time=time(22, 0),
            organizer_id=self.organizer_id,
            status=Event.Status.PUBLISHED,
            base_price=80000.00,
            is_featured=True
        )

    def test_list_events(self):
        url = reverse("event-list-create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data.get("results", response.data)), 1)

    def test_event_filter_by_city(self):
        url = reverse("event-list-create")
        response = self.client.get(f"{url}?city=Tashkent")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["venue_city"], "Tashkent")

    def test_event_filter_by_category(self):
        url = reverse("event-list-create")
        response = self.client.get(f"{url}?category=concert")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)

    def test_hall_seat_layout(self):
        url = reverse("hall-seats-layout", kwargs={"hall_id": self.hall.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("rows", response.data)
        self.assertIn("A", response.data["rows"])
        self.assertEqual(len(response.data["seats"]), 2)

    def test_seed_seats_endpoint(self):
        new_hall = Hall.objects.create(venue=self.venue, name="Cinema Hall 2", total_seats=0)
        url = reverse("hall-seed-seats", kwargs={"hall_id": new_hall.id})
        response = self.client.post(url, {
            "rows": ["A", "B", "C"],
            "seats_per_row": 5,
            "base_price": 40000
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_hall.refresh_from_db()
        self.assertEqual(new_hall.total_seats, 15)
        self.assertEqual(Seat.objects.filter(hall=new_hall).count(), 15)
