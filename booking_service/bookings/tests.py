import uuid
from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from bookings.models import Booking, ReservedSeat, Ticket
from bookings.services import BookingService


class BookingServiceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_id = uuid.uuid4()
        self.other_user_id = uuid.uuid4()
        self.event_id = uuid.uuid4()
        self.seat_1_id = uuid.uuid4()
        self.seat_2_id = uuid.uuid4()

        self.seats_data = [
            {
                "seat_id": str(self.seat_1_id),
                "row_number": "A",
                "seat_number": 1,
                "seat_type": "VIP",
                "price": 100000.00,
            },
            {
                "seat_id": str(self.seat_2_id),
                "row_number": "A",
                "seat_number": 2,
                "seat_type": "VIP",
                "price": 100000.00,
            },
        ]

    def test_seat_reservation_success(self):
        url = reverse("booking-create")
        payload = {
            "user_id": str(self.user_id),
            "event_id": str(self.event_id),
            "seats": self.seats_data,
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["booking_status"], "PENDING")
        self.assertEqual(Decimal(str(response.data["total_price"])), Decimal("200000.00"))
        self.assertEqual(len(response.data["reserved_seats"]), 2)

    def test_double_booking_prevention(self):
        # User 1 reserves seat
        booking = BookingService.reserve_seats(
            user_id=str(self.user_id),
            event_id=str(self.event_id),
            seats_data=self.seats_data,
        )
        self.assertIsNotNone(booking)

        # User 2 attempts to reserve the same seat while still locked
        url = reverse("booking-create")
        payload = {
            "user_id": str(self.other_user_id),
            "event_id": str(self.event_id),
            "seats": [self.seats_data[0]],  # Conflicting seat
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("error", response.data)

    def test_booking_expiration_and_release(self):
        # Create a booking with expired timestamp
        booking = Booking.objects.create(
            user_id=self.user_id,
            event_id=self.event_id,
            total_price=Decimal("100000.00"),
            booking_status=Booking.Status.PENDING,
            expires_at=timezone.now() - timedelta(minutes=5),  # already expired
        )
        ReservedSeat.objects.create(
            booking=booking,
            event_id=self.event_id,
            seat_id=self.seat_1_id,
            row_number="A",
            seat_number=1,
            price=Decimal("100000.00"),
            status=ReservedSeat.Status.PENDING,
            expires_at=booking.expires_at,
        )

        released_count = BookingService.release_expired_bookings()
        self.assertEqual(released_count, 1)

        booking.refresh_from_db()
        self.assertEqual(booking.booking_status, Booking.Status.EXPIRED)

        # Now other user should be able to book this seat successfully
        new_booking = BookingService.reserve_seats(
            user_id=str(self.other_user_id),
            event_id=str(self.event_id),
            seats_data=[self.seats_data[0]],
        )
        self.assertIsNotNone(new_booking)
        self.assertEqual(new_booking.booking_status, Booking.Status.PENDING)

    def test_booking_confirmation_and_qr_ticket_generation(self):
        booking = BookingService.reserve_seats(
            user_id=str(self.user_id),
            event_id=str(self.event_id),
            seats_data=self.seats_data,
        )
        confirmed_booking = BookingService.confirm_booking(booking_id=str(booking.id))
        self.assertEqual(confirmed_booking.booking_status, Booking.Status.CONFIRMED)

        # Verify tickets and QR codes were generated
        tickets = Ticket.objects.filter(booking=confirmed_booking)
        self.assertEqual(tickets.count(), 2)
        for ticket in tickets:
            self.assertTrue(ticket.ticket_number.startswith("TG-"))
            self.assertIsNotNone(ticket.qr_code_image)
            self.assertFalse(ticket.is_used)

    def test_ticket_verification_entrance_workflow(self):
        booking = BookingService.reserve_seats(
            user_id=str(self.user_id),
            event_id=str(self.event_id),
            seats_data=[self.seats_data[0]],
        )
        BookingService.confirm_booking(booking_id=str(booking.id))
        ticket = Ticket.objects.get(booking=booking)

        # 1. First verification should succeed
        url = reverse("ticket-verify")
        res1 = self.client.post(url, {"ticket_number": ticket.ticket_number}, format="json")
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertTrue(res1.data["valid"])

        # 2. Second verification should be rejected as already used
        res2 = self.client.post(url, {"ticket_number": ticket.ticket_number}, format="json")
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(res2.data["valid"])
