#!/usr/bin/env python
"""
TicketGo - Sample Data Seeder
Runs migrations and populates sample venues, halls, seats, events, and user accounts.
"""

import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def run_in_service(service_name, script_code):
    cwd = os.path.join(BASE_DIR, service_name)
    print(f"\n[MIGRATING & SEEDING] {service_name}...")
    subprocess.run([sys.executable, "manage.py", "migrate"], cwd=cwd, check=True)
    subprocess.run([sys.executable, "manage.py", "shell", "-c", script_code], cwd=cwd, check=True)

USER_SEED_SCRIPT = """
from accounts.models import User
admin, _ = User.objects.get_or_create(
    email='admin@ticketgo.uz',
    defaults={
        'phone_number': '+998901112233',
        'full_name': 'TicketGo Administrator',
        'role': User.Role.ADMIN,
        'is_staff': True,
        'is_superuser': True,
        'is_verified': True,
    }
)
admin.set_password('Admin12345!')
admin.save()

organizer, _ = User.objects.get_or_create(
    email='iticket@ticketgo.uz',
    defaults={
        'phone_number': '+998902223344',
        'full_name': 'Tashkent Live Concerts LLC',
        'role': User.Role.ORGANIZER,
        'is_verified': True,
    }
)
organizer.set_password('Organizer12345!')
organizer.save()

customer, _ = User.objects.get_or_create(
    email='jasur@ticketgo.uz',
    defaults={
        'phone_number': '+998903334455',
        'full_name': 'Jasur Rashidov',
        'role': User.Role.CUSTOMER,
        'is_verified': True,
    }
)
customer.set_password('Customer12345!')
customer.save()
print('>>> User Service seeded successfully: admin@ticketgo.uz, iticket@ticketgo.uz, jasur@ticketgo.uz')
"""

EVENT_SEED_SCRIPT = """
import uuid
from decimal import Decimal
from datetime import date, time, timedelta
from events.models import Venue, Hall, Seat, Event

humo, _ = Venue.objects.get_or_create(
    name='Humo Arena',
    defaults={
        'address': "Beshyog'och Street, Chilanzar",
        'city': 'Tashkent',
        'description': 'Multi-functional ice complex and major indoor concert arena in Uzbekistan.',
    }
)
humo_hall, _ = Hall.objects.get_or_create(
    venue=humo,
    name='Main Arena Bowl',
    defaults={'total_seats': 96}
)

if Seat.objects.filter(hall=humo_hall).count() == 0 or Seat.objects.filter(hall=humo_hall).count() < 400:
    Seat.objects.filter(hall=humo_hall).delete()
    seats_to_create = []
    for row_num in range(1, 21):
        row_str = str(row_num)
        if row_num <= 4:
            st = Seat.SeatType.VIP
            pr = Decimal('150000.00')
        elif row_num <= 14:
            st = Seat.SeatType.STANDARD
            pr = Decimal('100000.00')
        else:
            st = Seat.SeatType.ECONOMY
            pr = Decimal('70000.00')

        for num in range(1, 21):
            seats_to_create.append(Seat(
                hall=humo_hall,
                row_number=row_str,
                seat_number=num,
                seat_type=st,
                price=pr,
                category=st
            ))
    Seat.objects.bulk_create(seats_to_create)
    humo_hall.total_seats = len(seats_to_create)
    humo_hall.save()
    print(f'>>> Seeded {len(seats_to_create)} seats (20 rows x 20 seats) for {humo.name}')

organizer_id = uuid.uuid4()
events_data = [
    {
        'title': 'Yulduz Usmonova - Bahor Nafasi 2026',
        'category': Event.Category.CONCERT,
        'description': 'The Queen of Uzbek Pop Music live in a breathtaking spring concert program at Humo Arena.',
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=14),
        'start_time': time(19, 0),
        'base_price': Decimal('100000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1514525253161-7a46d19cd819?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': 'Konsta - Inson Jonli Konserti 2026',
        'category': Event.Category.CONCERT,
        'description': "O'zbek rap va zamonaviy musiqa yulduzi Konsta ning Humo Arenadagi ulkan yakkaxon konserti.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=18),
        'start_time': time(19, 30),
        'base_price': Decimal('120000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': 'Jahongir Otajonov - Jonli Ijro Katta Shou',
        'category': Event.Category.CONCERT,
        'description': "Betakror ijodkor Jahongir Otajonov dan 100% jonli ovoz, xit qo'shiqlar va unutilmas shou dasturi.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=21),
        'start_time': time(19, 0),
        'base_price': Decimal('150000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1470225620780-dba8ba36b745?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': "Sevara Nazarkhan - O'zbekiston Bahori",
        'category': Event.Category.CONCERT,
        'description': "Dunyo sahnalarini zabt etgan Sevara Nazarkhan ning milliy va zamonaviy qo'shiqlaridan iborat konserti.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=25),
        'start_time': time(18, 30),
        'base_price': Decimal('130000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1465847899084-d164df4dedc6?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': 'Munisa Rizayeva - Yangi Xitlar 2026',
        'category': Event.Category.CONCERT,
        'description': "O'zbek estradasining eng yorqin yulduzi Munisa Rizayeva dan eng so'nggi premyerelar va sevimli taronalar.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=28),
        'start_time': time(19, 0),
        'base_price': Decimal('110000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1516450360452-9312f5e86fc7?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': 'Xamdam Sobirov - Yakkaxon Konsert Dasturi',
        'category': Event.Category.CONCERT,
        'description': "Millionlab tinglovchilar qalbidan joy olgan samimiy taronalar muallifi Xamdam Sobirov konserti.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=32),
        'start_time': time(19, 0),
        'base_price': Decimal('90000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=800&auto=format&fit=crop&q=80',
        'is_featured': False,
    },
    {
        'title': 'Dune: Prophecy - IMAX 3D Premiere',
        'category': Event.Category.CINEMA,
        'description': 'Epic cinematic experience on the largest screen with Dolby Atmos sound in Tashkent.',
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=5),
        'start_time': time(21, 30),
        'base_price': Decimal('65000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
    {
        'title': "O'tkan Kunlar - Academic Drama Performance",
        'category': Event.Category.THEATRE,
        'description': "Abdulla Qodiriy's masterpiece novel adapted for the grand theatrical stage.",
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=9),
        'start_time': time(18, 0),
        'base_price': Decimal('50000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1460723237483-7a6dc9d0b212?w=800&auto=format&fit=crop&q=80',
        'is_featured': False,
    },
    {
        'title': 'Tashkent Standup Comedy Showcase',
        'category': Event.Category.COMEDY,
        'description': 'Top comedians from Uzbekistan and Central Asia gathering for a hilarious 2-hour comedy special.',
        'venue': humo,
        'hall': humo_hall,
        'event_date': date.today() + timedelta(days=12),
        'start_time': time(20, 0),
        'base_price': Decimal('80000.00'),
        'poster_url': 'https://images.unsplash.com/photo-1585699324551-f6c309eedeca?w=800&auto=format&fit=crop&q=80',
        'is_featured': True,
    },
]

for ev in events_data:
    Event.objects.get_or_create(
        title=ev['title'],
        defaults={
            'category': ev['category'],
            'description': ev['description'],
            'venue': ev['venue'],
            'hall': ev['hall'],
            'event_date': ev['event_date'],
            'start_time': ev['start_time'],
            'base_price': ev['base_price'],
            'poster_url': ev['poster_url'],
            'organizer_id': organizer_id,
            'status': Event.Status.PUBLISHED,
            'is_featured': ev['is_featured'],
        }
    )
print(f'>>> Seeded {len(events_data)} events successfully.')
"""

def main():
    print("=" * 60)
    print("  TicketGo - Running Multi-Service Database Seeder")
    print("=" * 60)
    run_in_service("user_service", USER_SEED_SCRIPT)
    run_in_service("event_service", EVENT_SEED_SCRIPT)
    run_in_service("booking_service", "print('Booking Service database ready.')")
    run_in_service("payment_service", "print('Payment Service database ready.')")
    print("\n" + "=" * 60)
    print("  All microservices migrated and seeded successfully!")
    print("=" * 60)

if __name__ == "__main__":
    main()
