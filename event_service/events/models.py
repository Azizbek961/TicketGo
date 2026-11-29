import uuid
from django.db import models


class Venue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=500)
    city = models.CharField(max_length=100, default="Tashkent")
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "venues"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.city})"


class Hall(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name="halls")
    name = models.CharField(max_length=100)
    total_seats = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "halls"
        ordering = ["name"]

    def __str__(self):
        return f"{self.venue.name} - {self.name}"


class Seat(models.Model):
    class SeatType(models.TextChoices):
        VIP = "VIP", "VIP"
        STANDARD = "Standard", "Standard"
        ECONOMY = "Economy", "Economy"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name="seats")
    row_number = models.CharField(max_length=10)
    seat_number = models.PositiveIntegerField()
    seat_type = models.CharField(max_length=20, choices=SeatType.choices, default=SeatType.STANDARD)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=50000.00)  # In Uzbek Som (UZS)
    category = models.CharField(max_length=50, default="Standard")

    class Meta:
        db_table = "seats"
        unique_together = ("hall", "row_number", "seat_number")
        ordering = ["row_number", "seat_number"]

    def __str__(self):
        return f"Row {self.row_number}, Seat {self.seat_number} ({self.seat_type})"


class Event(models.Model):
    class Category(models.TextChoices):
        CONCERT = "concert", "Concert"
        CINEMA = "cinema", "Cinema"
        THEATRE = "theatre", "Theatre"
        COMEDY = "comedy", "Comedy"
        SPORTS = "sports", "Sports"
        OTHER = "other", "Other"

    class EventType(models.TextChoices):
        SINGLE = "single", "Single Show"
        RECURRING = "recurring", "Recurring"
        MOVIE = "movie", "Cinema Movie"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.CONCERT)
    event_type = models.CharField(max_length=20, choices=EventType.choices, default=EventType.SINGLE)
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name="events")
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name="events")
    event_date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField(null=True, blank=True)
    poster = models.ImageField(upload_to="posters/", null=True, blank=True)
    poster_url = models.URLField(max_length=1000, blank=True, null=True)
    organizer_id = models.UUIDField(db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PUBLISHED, db_index=True)
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=50000.00)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "events"
        ordering = ["event_date", "start_time"]

    def __str__(self):
        return f"{self.title} ({self.event_date} {self.start_time})"
