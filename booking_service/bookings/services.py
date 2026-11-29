import io
import json
import logging
import os
import secrets
from datetime import timedelta
from decimal import Decimal
import qrcode
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from .models import Booking, ReservedSeat, Ticket

logger = logging.getLogger("bookings.services")

# Event Bus Integration
try:
    from common.event_bus import (
        EVENT_BOOKING_CANCELLED,
        EVENT_BOOKING_CREATED,
        EVENT_BOOKING_EXPIRED,
        EVENT_TICKET_GENERATED,
        event_bus,
    )
except ImportError:
    event_bus = None
    EVENT_BOOKING_CREATED = "booking.created"
    EVENT_BOOKING_EXPIRED = "booking.expired"
    EVENT_BOOKING_CANCELLED = "booking.cancelled"
    EVENT_TICKET_GENERATED = "ticket.generated"


class BookingService:
    @staticmethod
    def _get_redis():
        try:
            import redis
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/3")
            return redis.from_url(redis_url, decode_responses=True)
        except Exception as e:
            logger.warning(f"Redis unavailable for locking: {e}. Relying on DB atomic transactions.")
            return None

    @classmethod
    def get_seat_availability(cls, event_id: str):
        """
        Returns real-time seat status for an event:
        - booked: confirmed seats
        - reserved: temporarily held seats (expires_at in future)
        - available: all other seats
        """
        now = timezone.now()
        # Clean up any stale in-memory or DB pending seats
        cls.release_expired_bookings()

        active_reservations = ReservedSeat.objects.filter(
            event_id=event_id,
            status__in=[ReservedSeat.Status.CONFIRMED, ReservedSeat.Status.PENDING]
        )

        booked_seat_ids = []
        reserved_seat_ids = []

        for r in active_reservations:
            if r.status == ReservedSeat.Status.CONFIRMED:
                booked_seat_ids.append(str(r.seat_id))
            elif r.status == ReservedSeat.Status.PENDING and r.expires_at > now:
                reserved_seat_ids.append(str(r.seat_id))

        return {
            "event_id": str(event_id),
            "booked_seats": booked_seat_ids,
            "reserved_seats": reserved_seat_ids,
        }

    @classmethod
    def reserve_seats(cls, user_id: str, event_id: str, seats_data: list[dict], expiration_minutes: int = 10):
        """
        Concurrency-safe booking creation using BOTH Redis temporary locking
        AND PostgreSQL atomic transactions with SELECT FOR UPDATE.
        Prevents double-booking even under extreme concurrent requests.
        """
        if not seats_data:
            raise ValueError("No seats selected for reservation.")

        now = timezone.now()
        expires_at = now + timedelta(minutes=expiration_minutes)
        seat_ids = [str(s["seat_id"]) for s in seats_data]
        r = cls._get_redis()

        # Step 1: Redis distributed lock validation
        lock_keys = [f"lock:event:{event_id}:seat:{sid}" for sid in seat_ids]
        acquired_locks = []

        if r:
            try:
                for lk in lock_keys:
                    # SET NX EX (10 minutes)
                    if r.set(lk, str(user_id), nx=True, ex=expiration_minutes * 60):
                        acquired_locks.append(lk)
                    else:
                        # Redis lock collision detected!
                        for alk in acquired_locks:
                            r.delete(alk)
                        raise ValueError("One or more selected seats are currently reserved by another customer.")
            except Exception as e:
                if "One or more selected seats" in str(e):
                    raise
                logger.warning(f"Redis lock check failed, proceeding with DB lock: {e}")

        # Step 2: Database atomic transaction with SELECT FOR UPDATE
        try:
            with transaction.atomic():
                # Lock existing reserved seats for this event
                existing_conflicts = ReservedSeat.objects.select_for_update().filter(
                    event_id=event_id,
                    seat_id__in=seat_ids,
                    status__in=[ReservedSeat.Status.CONFIRMED, ReservedSeat.Status.PENDING]
                )

                for conflict in existing_conflicts:
                    if conflict.status == ReservedSeat.Status.CONFIRMED:
                        raise ValueError(f"Seat Row {conflict.row_number} #{conflict.seat_number} is already booked.")
                    if conflict.status == ReservedSeat.Status.PENDING:
                        if conflict.expires_at > now:
                            raise ValueError(f"Seat Row {conflict.row_number} #{conflict.seat_number} is currently reserved.")
                        else:
                            # Expired reservation, release it
                            conflict.status = ReservedSeat.Status.RELEASED
                            conflict.save(update_fields=["status"])

                total_amount = sum(Decimal(str(s.get("price", 0))) for s in seats_data)

                # Create Booking
                booking = Booking.objects.create(
                    user_id=user_id,
                    event_id=event_id,
                    total_price=total_amount,
                    booking_status=Booking.Status.PENDING,
                    expires_at=expires_at,
                )

                # Create ReservedSeats
                reserved_seats = []
                for s in seats_data:
                    rs = ReservedSeat.objects.create(
                        booking=booking,
                        event_id=event_id,
                        seat_id=s["seat_id"],
                        row_number=s.get("row_number", "A"),
                        seat_number=s.get("seat_number", 1),
                        seat_type=s.get("seat_type", "Standard"),
                        price=Decimal(str(s.get("price", 0))),
                        status=ReservedSeat.Status.PENDING,
                        expires_at=expires_at,
                    )
                    reserved_seats.append(rs)

                # Publish booking.created event
                if event_bus:
                    event_bus.publish(
                        EVENT_BOOKING_CREATED,
                        {
                            "booking_id": str(booking.id),
                            "user_id": str(booking.user_id),
                            "event_id": str(booking.event_id),
                            "total_price": str(booking.total_price),
                            "expires_at": booking.expires_at.isoformat(),
                            "seats": [
                                {
                                    "seat_id": str(rs.seat_id),
                                    "row": rs.row_number,
                                    "number": rs.seat_number,
                                    "price": str(rs.price)
                                }
                                for rs in reserved_seats
                            ]
                        }
                    )

                logger.info(f"Reservation created: Booking {booking.id} for user {user_id}")
                return booking

        except Exception:
            # Clean up Redis locks on failure
            if r:
                for lk in acquired_locks:
                    try:
                        r.delete(lk)
                    except Exception:
                        pass
            raise

    @classmethod
    def confirm_booking(cls, booking_id: str, payment_id: str = None) -> Booking:
        """
        Transition booking to CONFIRMED, update seat status, and generate QR tickets.
        """
        with transaction.atomic():
            booking = Booking.objects.select_for_update().get(id=booking_id)

            if booking.booking_status == Booking.Status.CONFIRMED:
                return booking  # Idempotent

            if booking.booking_status == Booking.Status.EXPIRED:
                raise ValueError("Cannot confirm expired booking.")

            booking.booking_status = Booking.Status.CONFIRMED
            booking.save(update_fields=["booking_status", "updated_at"])

            # Update reserved seats to CONFIRMED
            reserved_seats = ReservedSeat.objects.filter(booking=booking)
            for rs in reserved_seats:
                rs.status = ReservedSeat.Status.CONFIRMED
                rs.save(update_fields=["status"])

            # Generate individual tickets with QR codes
            generated_tickets = []
            for rs in reserved_seats:
                ticket = cls._generate_ticket(booking, rs)
                generated_tickets.append(ticket)

            # Publish ticket.generated event
            if event_bus:
                event_bus.publish(
                    EVENT_TICKET_GENERATED,
                    {
                        "booking_id": str(booking.id),
                        "user_id": str(booking.user_id),
                        "event_id": str(booking.event_id),
                        "ticket_count": len(generated_tickets),
                        "tickets": [
                            {
                                "ticket_id": str(t.id),
                                "ticket_number": t.ticket_number,
                                "row": t.row_number,
                                "number": t.seat_number
                            }
                            for t in generated_tickets
                        ]
                    }
                )

            logger.info(f"Booking {booking.id} confirmed and {len(generated_tickets)} tickets generated.")
            return booking

    @classmethod
    def _generate_ticket(cls, booking: Booking, reserved_seat: ReservedSeat) -> Ticket:
        """
        Generates a secure QR code and ticket record.
        """
        rand_token = secrets.token_hex(4).upper()
        ticket_number = f"TG-{timezone.now().year}-{rand_token}"

        qr_payload = {
            "ticket_number": ticket_number,
            "booking_id": str(booking.id),
            "event_id": str(booking.event_id),
            "user_id": str(booking.user_id),
            "seat_id": str(reserved_seat.seat_id),
            "row": reserved_seat.row_number,
            "seat": reserved_seat.seat_number,
            "issued_at": timezone.now().isoformat(),
        }
        qr_data_str = json.dumps(qr_payload)

        # Generate QR Code image in-memory
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_data_str)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0F172A", back_color="#FFFFFF")

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        file_name = f"qr_{ticket_number}.png"

        ticket = Ticket(
            booking=booking,
            ticket_number=ticket_number,
            user_id=booking.user_id,
            event_id=booking.event_id,
            seat_id=reserved_seat.seat_id,
            row_number=reserved_seat.row_number,
            seat_number=reserved_seat.seat_number,
            seat_type=reserved_seat.seat_type,
            price=reserved_seat.price,
            qr_code_data=qr_data_str,
        )
        ticket.qr_code_image.save(file_name, ContentFile(buffer.getvalue()), save=False)
        ticket.save()
        return ticket

    @classmethod
    def release_expired_bookings(cls):
        """
        Background task to release expired seat reservations after 10 minutes.
        """
        now = timezone.now()
        expired_bookings = Booking.objects.filter(
            booking_status=Booking.Status.PENDING,
            expires_at__lte=now
        )

        r = cls._get_redis()
        count = 0

        for b in expired_bookings:
            with transaction.atomic():
                b.booking_status = Booking.Status.EXPIRED
                b.save(update_fields=["booking_status", "updated_at"])

                seats = ReservedSeat.objects.filter(booking=b)
                for s in seats:
                    s.status = ReservedSeat.Status.RELEASED
                    s.save(update_fields=["status"])
                    if r:
                        lock_key = f"lock:event:{b.event_id}:seat:{s.seat_id}"
                        try:
                            r.delete(lock_key)
                        except Exception:
                            pass

                if event_bus:
                    event_bus.publish(
                        EVENT_BOOKING_EXPIRED,
                        {"booking_id": str(b.id), "event_id": str(b.event_id), "user_id": str(b.user_id)}
                    )
                count += 1

        if count > 0:
            logger.info(f"Released {count} expired bookings.")
        return count

    @classmethod
    def cancel_booking(cls, booking_id: str, user_id: str = None) -> Booking:
        """
        Cancel booking and release seats.
        """
        with transaction.atomic():
            query = Booking.objects.select_for_update().filter(id=booking_id)
            if user_id:
                query = query.filter(user_id=user_id)
            booking = query.first()

            if not booking:
                raise ValueError("Booking not found.")

            booking.booking_status = Booking.Status.CANCELLED
            booking.save(update_fields=["booking_status", "updated_at"])

            r = cls._get_redis()
            seats = ReservedSeat.objects.filter(booking=booking)
            for s in seats:
                s.status = ReservedSeat.Status.RELEASED
                s.save(update_fields=["status"])
                if r:
                    try:
                        r.delete(f"lock:event:{booking.event_id}:seat:{s.seat_id}")
                    except Exception:
                        pass

            if event_bus:
                event_bus.publish(
                    EVENT_BOOKING_CANCELLED,
                    {"booking_id": str(booking.id), "user_id": str(booking.user_id), "event_id": str(booking.event_id)}
                )

            return booking
