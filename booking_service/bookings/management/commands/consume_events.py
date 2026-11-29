import logging
from django.core.management.base import BaseCommand

logger = logging.getLogger("bookings.consumer")


class Command(BaseCommand):
    help = "Consumes RabbitMQ events for Booking Service (e.g., payment.success, payment.failed)."

    def handle(self, *args, **options):
        from common.event_bus import (
            EVENT_PAYMENT_FAILED,
            EVENT_PAYMENT_SUCCESS,
            event_bus,
        )
        from bookings.services import BookingService

        def on_event(event_type: str, data: dict) -> bool:
            logger.info(f"Booking Service received event '{event_type}': {data}")
            booking_id = data.get("booking_id")
            if not booking_id:
                return True

            if event_type == EVENT_PAYMENT_SUCCESS:
                payment_id = data.get("payment_id")
                try:
                    BookingService.confirm_booking(booking_id=booking_id, payment_id=payment_id)
                    logger.info(f"Auto-confirmed booking {booking_id} on payment success.")
                except Exception as e:
                    logger.error(f"Failed to confirm booking {booking_id}: {e}")
                    return False
            elif event_type == EVENT_PAYMENT_FAILED:
                logger.info(f"Payment failed for booking {booking_id}, booking remains pending until timeout.")

            return True

        self.stdout.write(self.style.SUCCESS("Starting RabbitMQ consumer for Booking Service..."))
        event_bus.consume(
            queue_name="booking_service_queue",
            binding_keys=[EVENT_PAYMENT_SUCCESS, EVENT_PAYMENT_FAILED],
            callback=on_event
        )
