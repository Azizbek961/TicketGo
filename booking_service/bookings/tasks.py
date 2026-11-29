from celery import shared_task
import logging
from .services import BookingService

logger = logging.getLogger("bookings.tasks")

@shared_task
def release_expired_bookings_task():
    """
    Celery periodic task to automatically find and release expired reservations.
    """
    try:
        count = BookingService.release_expired_bookings()
        return f"Successfully processed expired bookings. Count: {count}"
    except Exception as e:
        logger.error(f"Error in release_expired_bookings_task: {e}")
        return f"Failed: {e}"
