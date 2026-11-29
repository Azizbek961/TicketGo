import uuid
from django.db import models
from django.utils import timezone


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Payment"
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        EXPIRED = "EXPIRED", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(db_index=True)
    event_id = models.UUIDField(db_index=True)
    total_price = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    booking_status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Booking {self.id} - User {self.user_id} [{self.booking_status}]"

    @property
    def is_expired(self):
        return self.booking_status == self.Status.PENDING and timezone.now() > self.expires_at


class ReservedSeat(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        RELEASED = "RELEASED", "Released"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="reserved_seats")
    event_id = models.UUIDField(db_index=True)
    seat_id = models.UUIDField(db_index=True)
    row_number = models.CharField(max_length=10)
    seat_number = models.PositiveIntegerField()
    seat_type = models.CharField(max_length=50, default="Standard")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    expires_at = models.DateTimeField(db_index=True)

    class Meta:
        db_table = "reserved_seats"
        indexes = [
            models.Index(fields=["event_id", "seat_id", "status"]),
        ]

    def __str__(self):
        return f"Event {self.event_id} - Row {self.row_number} Seat {self.seat_number} [{self.status}]"


class Ticket(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="tickets")
    ticket_number = models.CharField(max_length=64, unique=True, db_index=True)
    user_id = models.UUIDField(db_index=True)
    event_id = models.UUIDField(db_index=True)
    seat_id = models.UUIDField()
    row_number = models.CharField(max_length=10)
    seat_number = models.PositiveIntegerField()
    seat_type = models.CharField(max_length=50, default="Standard")
    price = models.DecimalField(max_digits=12, decimal_places=2)
    qr_code_image = models.ImageField(upload_to="qrcodes/", null=True, blank=True)
    qr_code_data = models.TextField()
    is_used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tickets"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Ticket {self.ticket_number} (Row {self.row_number}, Seat {self.seat_number})"
