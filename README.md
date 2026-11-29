# 🎫 TicketGo — Mikroxizmatlar Arxitekturasiga Asoslangan Chipta Sotish Platformasi

**TicketGo** — O'zbekiston ko'ngilochar bozori (konsertlar, kinolar, teatrlar, sport musobaqalari) uchun maxsus ishlab chiqilgan, yuqori yuklamalarga chidamli, to'liq mikroxizmatli (microservices-based) zamonaviy onlayn chipta band qilish va sotish platformasi.

Loyihada **Payme**, **Click**, **Uzum Bank** to'lov tizimlari integratsiyasi, milliy valyuta (**UZS**), interaktiv joy tanlash (Seat Map), QR-kodli chiptalar generatsiyasi hamda 3 ta tilda (O'zbek, Rus, Ingliz) to'liq xizmat ko'rsatish imkoniyati mavjud.

---

## 🏛️ 1. Tizim Arxitekturasi (System Architecture)

Loyiha to'liq **Microservices Architecture (Mikroxizmatlar arxitekturasi)** va **Event-Driven Architecture (Hodisalarga asoslangan arxitektura)** tamoyillari asosida qurilgan.

```mermaid
flowchart TD
    Client["🌐 Foydalanuvchi Brauzeri / Frontend (Bootstrap 5, UZ/RU/EN)"]
    Nginx["🛡️ Nginx Reverse Proxy & Ingress (Port 80)"]
    Gateway["🚪 API Gateway (Django / DRF, Port 8000)"]
    
    subgraph Microservices ["Mustaqil Django Mikroxizmatlari"]
        US["👤 User Service\n(Port 8001)"]
        ES["🎭 Event Service\n(Port 8002)"]
        BS["🎟️ Booking Service\n(Port 8003)"]
        PS["💳 Payment Service\n(Port 8004)"]
    end
    
    subgraph Infrastructure ["Ma'lumotlar Bazalari va Xabarlar Shlyuzi"]
        DB1[("🗄️ user_db\n(PostgreSQL 16)")]
        DB2[("🗄️ event_db\n(PostgreSQL 16)")]
        DB3[("🗄️ booking_db\n(PostgreSQL 16)")]
        DB4[("🗄️ payment_db\n(PostgreSQL 16)")]
        Redis[("⚡ Redis 7\n(Distributed Locks, Cache, Celery)")]
        RabbitMQ{{"📬 RabbitMQ 3.13\n(Topic Exchange: ticketgo.events)"}}
        CeleryWorker["⚙️ Celery Worker & Beat\n(10 daqiqalik muddati o'tgan o'rinlarni tozalash)"]
        EventConsumer["🔄 Booking Event Consumer\n(RabbitMQ orqali to'lovlarni sinxronlash)"]
    end

    Client -->|HTTP / REST| Nginx
    Nginx -->|/api/v1/*| Gateway
    Nginx -->|/ & /static/* & /media/*| Client
    
    Gateway -->|/api/v1/auth/*, /users/*| US
    Gateway -->|/api/v1/events/*| ES
    Gateway -->|/api/v1/bookings/*, /tickets/*| BS
    Gateway -->|/api/v1/payments/*| PS
    
    US --- DB1
    ES --- DB2
    BS --- DB3
    PS --- DB4
    
    BS <-->|Distributed Lock (SET NX EX 600)| Redis
    BS <--> CeleryWorker
    BS <--> EventConsumer
    
    %% Asinxron hodisalar
    US -.->|user.created| RabbitMQ
    ES -.->|event.created| RabbitMQ
    BS -.->|booking.created, booking.expired, booking.cancelled| RabbitMQ
    PS -.->|payment.success, payment.failed| RabbitMQ
    RabbitMQ -.->|payment.success, payment.failed| EventConsumer
```

### 🔒 Mikroxizmatlarni Izolyatsiya Qilish Qoidalari:
1. **Database-per-Service (Har bir xizmat uchun alohida DB)**:
   - Hech bir xizmat boshqa xizmatning ma'lumotlar bazasiga to'g'ridan-to'g'ri ulanmaydi yoki jadvallarini o'qimaydi.
   - Alohida PostgreSQL bazalari: `user_db`, `event_db`, `booking_db`, `payment_db`.
2. **UUID orqali Mantiqiy Bog'lanish (Loose Coupling)**:
   - Mikroxizmatlararo ma'lumotlar faqatgina `UUID` identifikatorlari orqali bog'lanadi (`user_id`, `event_id`, `booking_id`, `organizer_id`). Jadvallararo xorijiy kalit (Foreign Key) cheklovlari xizmatlar chegarasini kesib o'tmaydi.
3. **Asinxron Bo'shliq (Asynchronous Decoupling)**:
   - Xizmatlar o'rtasidagi asosiy hodisalar RabbitMQ orqali `ticketgo.events` nomli topic exchange orqali asinxron uzatiladi.
4. **Markazlashgan Xavfsizlik**:
   - Mijoz so'rovlari bevosita mikroxizmatlarga bormaydi; barchasi API Gateway orqali filtrlanadi, tekshiriladi va foydalanuvchi ma'lumotlari (`X-User-Id`, `X-User-Role`, `X-User-Email`) xavfsiz ichki sarlavhalar ko'rinishida uzatiladi.

---

## 🧩 2. Mikroxizmatlar Tarkibi va Vazifalari (Microservices Breakdown)

| Mikroxizmat / Komponent | Port | Ma'lumotlar Bazasi | Asosiy Vazifalari va Mas'uliyati |
| :--- | :---: | :---: | :--- |
| **Nginx Ingress Proxy** | `80` | — | Statik/media fayllarni tezkor keshlab tarqatish, so'rovlarni API Gateway (`/api/*`) va Frontend (`/`) konteynerlariga yo'naltirish. |
| **API Gateway** | `8000` | SQLite / Cache | Yagona kirish darvozasi (Single Entrypoint), JWT tokenni tekshirish va dekodlash, Rate Limiting (120 req/min), CORS va markazlashgan xatoliklarni boshqarish. |
| **User Service** | `8001` | `user_db` (Postgres) | Ro'yxatdan o'tish, JWT autentifikatsiya, RBAC (Customer, Organizer, Admin rollari), profil boshqaruvi, SMS/Email orqali tasdiqlash. |
| **Event Service** | `8002` | `event_db` (Postgres) | Joylar (Venues), Zallar (Halls), Zallardagi o'rinlar (Seats) sxemasi va toifalari (VIP, Standard, Economy), Tadbirlar (Events) katalogi. |
| **Booking Service** | `8003` | `booking_db` (Postgres) | O'rinlarni 10 daqiqaga vaqtinchalik band qilish (Hold), Redis va DB lock orqali double-bookingdan himoya, chipta va QR-kod generatsiyasi (`TG-2026-XXXX`). |
| **Payment Service** | `8004` | `payment_db` (Postgres) | To'lovlarni qabul qilish, Idempotentlik himoyasi (`idempotency_key`), Payme, Click, Uzum va Test karta shlyuzlari, pulni qaytarish (Refund). |
| **Frontend Web App** | `3000` | SQLite / Cache | Bootstrap 5, Dark/Light rejim, ko'p tillilik (UZ/RU/EN), interaktiv joy tanlash xaritasi (Seat Map), mijoz va tashkilotchi boshqaruv paneli. |

---

### 🔍 Har Bir Mikroxizmatning Ichki Tuzilishi:

### 1. API Gateway (Port 8000)
- **Joylashuvi**: `api_gateway/`
- **Texnologiyasi**: Django, Django REST Framework, SimpleJWT, Requests.
- **Asosiy vazifalari**:
  - **Reverse Proxy**: Mijozdan kelgan so'rovni tahlil qiladi va mos mikroxizmatga yo'naltiradi (`/api/v1/auth` -> User Service, `/api/v1/events` -> Event Service va h.k.).
  - **JWT Token Enriçhment**: `Authorization: Bearer <token>` sarlavhasidan tokenni ajratib olib, uning yaroqliligini tekshiradi va mikroxizmatlarga quyidagi ichki sarlavhalarni qo'shib yuboradi:
    - `X-User-Id`: Foydalanuvchining UUID identifikatori.
    - `X-User-Role`: Foydalanuvchining roli (`customer`, `organizer`, `admin`).
    - `X-User-Email`: Foydalanuvchining elektron pochtasi.
  - **Rate Limiting Middleware**: Har bir mijoz IP-manzili uchun suriluvchi oyna (sliding window) algoritmi orqali minutiga ko'pi bilan **120 ta so'rov** qabul qiladi (oshganda HTTP 429 Too Many Requests qaytaradi).
  - **Centralized Error Handling**: Barcha kutilmagan ichki xatoliklarni ushlab, mijozga standart formatdagi JSON xatolik javobini taqdim etadi.

---

### 2. User Service (Port 8001)
- **Joylashuvi**: `user_service/`
- **Ma'lumotlar bazasi**: `user_db` (PostgreSQL)
- **Asosiy modellari**:
  - `User`: Foydalanuvchi ma'lumotlari (`id` (UUID), `email`, `phone_number`, `full_name`, `role`, `is_verified`, `is_active`).
  - Rol tizimi (RBAC):
    - `customer`: Oddiy chipta xaridori.
    - `organizer`: Tadbir tashkilotchisi (tadbir yaratish, zallarni tanlash, sotuv statistikasini ko'rish).
    - `admin`: Tizim administratori.
- **Autentifikatsiya**: `rest_framework_simplejwt` (Access va Refresh tokenlar).
- **Asinxron hodisa**: Yangi foydalanuvchi ro'yxatdan o'tganda RabbitMQ'ga `user.created` hodisasini yuboradi.

---

### 3. Event Service (Port 8002)
- **Joylashuvi**: `event_service/`
- **Ma'lumotlar bazasi**: `event_db` (PostgreSQL)
- **Asosiy modellari**:
  - `Venue`: Tadbir o'tkaziladigan bino/majmua (Masalan: "Humo Arena", "Xalqlar Do'stligi", "Alisher Navoiy nomidagi kino saroyi").
  - `Hall`: Bino ichidagi zal (Masalan: "Katta zal", "VIP sektor").
  - `Seat`: Zaldagi o'rinlar (Qator raqami `row_number`, o'rin raqami `seat_number`, toifasi `VIP / Standard / Economy`, narxi UZS valyutasida).
  - `Event`: Tadbir ma'lumotlari (Nomi, tavsifi, toifasi: `concert, cinema, theatre, comedy, sports`, boshlanish vaqti, afisha rasmi, `organizer_id` (UUID)).
- **Asinxron hodisa**: Yangi tadbir yaratilganda yoki e'lon qilinganda RabbitMQ'ga `event.created` hodisasini yuboradi.

---

### 4. Booking Service (Port 8003)
- **Joylashuvi**: `booking_service/`
- **Ma'lumotlar bazasi**: `booking_db` (PostgreSQL) va **Redis** (Kesh & Lock)
- **Asosiy modellari**:
  - `Booking`: Bandlik rekordi (`id`, `user_id`, `event_id`, `total_price`, `booking_status: PENDING / CONFIRMED / CANCELLED / EXPIRED`, `expires_at`).
  - `ReservedSeat`: Vaqtinchalik yoki doimiy band qilingan aniq o'rinlar (`booking`, `event_id`, `seat_id`, `row_number`, `seat_number`, `status: PENDING / CONFIRMED / RELEASED`).
  - `Ticket`: Rasmiylashtirilgan chipta (`id`, `ticket_number` (format: `TG-2026-XXXX`), `qr_code_image`, `qr_code_data`, `is_used`, `used_at`).
- **Yordamchi fon xizmatlari**:
  - `booking_celery_worker`: Celery vazifalarini asinxron bajaruvchi ishchi.
  - `booking_celery_beat`: Har 30 soniyada ishga tushib, muddati o'tgan (10 daqiqadan oshgan) PENDING holatidagi bandliklarni avtomatik aniqlaydi, o'rinlarni bo'shatadi va Redis kalitlarini o'chiradi.
  - `booking_event_consumer`: RabbitMQ orqali `payment.success` xabari kelishi bilan tegishli buyurtmani avtomatik tasdiqlaydi (`CONFIRMED`) va har bir o'rin uchun noyob QR-kodli chipta generatsiya qiladi.

---

### 5. Payment Service (Port 8004)
- **Joylashuvi**: `payment_service/`
- **Ma'lumotlar bazasi**: `payment_db` (PostgreSQL)
- **Asosiy modellari**:
  - `Payment`: To'lov yozuvi (`id`, `booking_id`, `user_id`, `amount`, `currency: UZS`, `payment_method: PAYME / CLICK / UZUM / SIMULATED`, `transaction_id`, `payment_status: PENDING / SUCCESS / FAILED / REFUNDED`, `idempotency_key`, `gateway_response`).
  - `Refund`: Pulni qaytarish arizalari (`payment`, `amount`, `reason`, `status: PENDING / APPROVED / REJECTED / PROCESSED`).
- **To'lov adapterlari (Payment Adapters)**:
  - `PaymeAdapter`: Payme JSON-RPC 2.0 protokoli (CheckPerformTransaction, CreateTransaction, PerformTransaction).
  - `ClickAdapter`: Click tizimi uchun Prepare va Complete bosqichlari.
  - `SimulatedPaymentAdapter`: Test rejimida karta raqami, amal qilish muddati va CVV orqali to'lovni simulyatsiya qilish.
- **Idempotentlik himoyasi**: `idempotency_key` orqali tarmoqdagi uzilishlar yoki mijozning qayta-qayta to'lov tugmasini bosishi natijasida hisobdan ortiqcha pul yechilishining oldi olinadi.
- **Kommunikatsiya**: To'lov muvaffaqiyatli yakunlangach, RabbitMQ ga `payment.success` hodisasini chiqaradi hamda zaxira (fallback) sifatida Booking Service'ga to'g'ridan-to'g'ri REST callback so'rovini yuboradi.

---

### 6. Frontend Web Application (Port 3000)
- **Joylashuvi**: `frontend/`
- **Texnologiyasi**: Django Web, Bootstrap 5, FontAwesome, JavaScript (ES6).
- **Asosiy imkoniyatlari**:
  - Responsive dizayn (mobil, planshet, kompyuter uchun to'liq moslashuvchan).
  - Tungi va kunduzgi rejim (Dark / Light mode).
  - 3 xil til qo'llab-quvvatlanishi: O'zbekcha, Ruscha, Inglizcha (UZ / RU / EN).
  - **Interaktiv o'rinlar xaritasi (Interactive Seat Map)**: zal ko'rinishida o'rinlarning real holatini vizual ko'rsatish:
    - 🟢 **Yashil (`#10B981`)**: Bo'sh o'rin (sotib olish mumkin).
    - 🔴 **Qizil (`#EF4444`)**: Sotilgan va tasdiqlangan o'rin.
    - 🟡 **Sariq (`#F59E0B`)**: Vaqtinchalik band qilingan o'rin (10 daqiqalik hold).
    - 🔵 **Ko'k (`#3B82F6`)**: Hozirda foydalanuvchi tomonidan tanlangan o'rin.
  - Foydalanuvchi shaxsiy kabineti ("Mening chiptalarim", QR-kodni yuklab olish).
  - Tashkilotchi va Admin boshqaruv paneli (Tadbir yaratish, joylashtirish, tushumlar tahlili).

---

## ⚡ 3. Konkurentlik va "Double-Booking" Muammosiga Yechim

Ommabop tadbirlarda bir vaqtning o'zida yuzlab foydalanuvchilar bir xil o'rinni band qilishga urinishi mumkin. TicketGo platformasi **ikki bosqichli qulflash arxitekturasi (Dual-Layer Locking Architecture)** orqali buni 100% kafolatli bartaraf etadi:

```
[Mijoz so'rovi]
       │
       ▼
1-BOSQICH: Redis Distributed Lock (Past kechikish, xotirada tekshirish)
       │  Qulf kaliti: lock:event:{event_id}:seat:{seat_id}
       │  Buyruq: SET NX EX 600 (10 daqiqa TTL)
       ├──> Agar kalit mavjud bo'lsa ──> ❌ HTTP 409 Conflict (O'rin band qilingan)
       │
       ▼
2-BOSQICH: PostgreSQL Row Lock (Tranzaksiyada qat'iy tekshirish)
       │  Buyruq: transaction.atomic() + ReservedSeat.objects.select_for_update()
       │  Tekshirish: O'rin avval CONFIRMED yoki PENDING qilinmaganmi?
       ├──> Ziddiyat aniqlansa ───────> ❌ Rollback va Redis lock bekor qilinadi
       │
       ▼
[Muvaffaqiyatli band qilish]: Booking yaratiladi (Holati: PENDING, 10 daqiqa vaqt beriladi)
       │
       ▼
3-BOSQICH: Celery Beat orqali avtomatik tozalash (Background Cleanup)
       │  Har 30 soniyada ishga tushadi: expires_at < NOW() bo'lganlarni tekshiradi
       └──> Muddati o'tgan bo'lsa: Holati EXPIRED qilinadi, o'rin bo'shatiladi (RELEASED),
            Redis kaliti o'chiriladi va booking.expired hodisasi tarqatiladi.
```

---

## 📬 4. Asinxron Hodisalar va RabbitMQ Event Bus

Tizimdagi mikroxizmatlar RabbitMQ `ticketgo.events` Topic Exchange orqali bog'langan:

```mermaid
sequenceDiagram
    autonumber
    actor User as 👤 Mijoz
    participant FE as 🌐 Frontend Web
    participant GW as 🚪 API Gateway
    participant BS as 🎟️ Booking Service
    participant PS as 💳 Payment Service
    participant MQ as 📬 RabbitMQ Bus
    participant RD as ⚡ Redis Lock
    
    User->>FE: Tadbir va o'rinlarni tanlaydi
    FE->>GW: POST /api/v1/bookings/
    GW->>BS: So'rovni uzatadi (X-User-Id bilan)
    BS->>RD: Redis SET NX EX 600 (Seat Lock)
    BS->>BS: DB select_for_update() & Booking yaratish
    BS-->>MQ: Publish: booking.created
    BS-->>GW: Booking ID & 10 daqiqalik hisoblagich
    GW-->>FE: To'lov sahifasiga yo'naltirish
    
    User->>FE: To'lov tizimini tanlaydi (Payme / Click / Uzum)
    FE->>GW: POST /api/v1/payments/process/
    GW->>PS: To'lov so'rovi (idempotency_key bilan)
    PS->>PS: To'lovni amalga oshirish & tranzaksiyani saqlash
    PS-->>MQ: Publish: payment.success
    PS->>BS: REST Fallback (Direct Callback /confirm/)
    
    MQ->>BS: Consume: payment.success
    BS->>BS: Booking status -> CONFIRMED
    BS->>BS: O'rinlar status -> CONFIRMED
    BS->>BS: Har bir o'ringa QR-kodli Ticket generatsiya qilish
    BS-->>MQ: Publish: ticket.generated
    
    FE->>GW: Chiptalar ro'yxatini so'rash
    GW->>BS: GET /api/v1/tickets/my/
    BS-->>FE: Chiptalar va QR-kodlar
    FE-->>User: Chiptalarni taqdim etish (Yuklab olish / Ko'rish)
```

### RabbitMQ Hodisalar Ro'yxati:

| Hodisa Turi (`routing_key`) | Yuboruvchi Xizmat | Qabul Qiluvchi Xizmat | Maqsadi va Natijasi |
| :--- | :--- | :--- | :--- |
| `user.created` | User Service | Event, Notification | Yangi foydalanuvchi profilini yaratish yoki tabrik xati yuborish. |
| `event.created` | Event Service | Notification, Search | Yangi tadbir haqida e'lon berish va qidiruv tizimini yangilash. |
| `booking.created` | Booking Service | Payment Service | Yangi buyurtma rezervatsiyasi yaratilganligini qayd etish. |
| `booking.expired` | Booking Service | Event Service, Redis | 10 daqiqada to'lanmagan o'rinlarni zudlik bilan umumiy sotuvga qaytarish. |
| `booking.cancelled` | Booking Service | Payment Service | Foydalanuvchi o'z buyurtmasini bekor qilganda o'rinlarni bo'shatish. |
| `payment.success` | Payment Service | Booking Service | Buyurtmani tasdiqlash, o'rinlarni doimiy biriktirish va chiptalarni yaratish. |
| `payment.failed` | Payment Service | Booking Service, User | To'lovdagi xatolikni bildirish, mijozga qayta urinish imkonini berish. |
| `ticket.generated` | Booking Service | Notification Service | Tayyor QR-kodli chipta ma'lumotlarini mijozga SMS/Email orqali yo'llash. |

---

## 🛠️ 5. Texnologiyalar Steki (Tech Stack)

- **Backend tili**: Python 3.11+
- **Veb-freymvork**: Django 5.x & Django REST Framework (DRF)
- **Asinxron vazifalar**: Celery 5.x & Celery Beat
- **Xabarlar brokeri**: RabbitMQ 3.13 (pika kutubxonasi orqali)
- **Kesh va tarqatilgan qulflar**: Redis 7
- **Ma'lumotlar bazasi**: PostgreSQL 16 (Multi-database konfiguratsiyasi)
- **Reverse Proxy va Web Server**: Nginx 1.25 & Gunicorn WSGI
- **Konteynerlashtirish**: Docker & Docker Compose
- **Frontend**: Django Templates, Bootstrap 5, Vanilla JavaScript, HTML5/CSS3
- **Chiptalar formati**: QRCode (PNG tasvirlar) & JSON xavfsizlik imzosi

---

## 🚀 6. Loyihani Ishga Tushirish (Quick Start)

### 1-qadam: Repozitoriyani sozlash
Atrof-muhit o'zgaruvchilari faylini nusxalang:

```bash
cp .env.example .env
```

### 2-qadam: Docker Compose orqali barcha xizmatlarni ishga tushirish

```bash
docker compose up --build -d
```

### Xizmatlar va Portlar xaritasi:
- **Asosiy Veb Ilova (Frontend)**: [http://localhost](http://localhost) (yoki [http://localhost:3000](http://localhost:3000))
- **API Gateway**: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
- **User Service**: [http://localhost:8001](http://localhost:8001)
- **Event Service**: [http://localhost:8002](http://localhost:8002)
- **Booking Service**: [http://localhost:8003](http://localhost:8003)
- **Payment Service**: [http://localhost:8004](http://localhost:8004)
- **RabbitMQ Dashboard**: [http://localhost:15672](http://localhost:15672) (Login: `ticketgo_user`, Parol: `ticketgo_rabbit_pass`)

---

## 🧪 7. Testlash va Demo Ma'lumotlarni Yuklash (Demo Seeding)

### Avtomatlashtirilgan testlarni ishga tushirish:
Tizimdagi barcha 4 ta mikroxizmat, Event Bus va Gateway yaxlitligini bitta buyruq bilan tekshirish:

```bash
python run_all_tests.py
```

### Demo ma'lumotlarni to'ldirish (Seeding):
Barcha jadvallarni migratsiya qilib, namunaviy zallar, joylar, o'rinlar, konsertlar va foydalanuvchilarni bazaga yuklash:

```bash
python seed_demo_data.py
```

#### Tizimga kirish uchun tayyor hisoblar (Demo Credentials):
- 👑 **Administrator**: `admin@ticketgo.uz` / `Admin12345!`
- 🎪 **Tashkilotchi (Organizer)**: `iticket@ticketgo.uz` / `Organizer12345!`
- 🙋 **Mijoz (Customer)**: `jasur@ticketgo.uz` / `Customer12345!`

---

## 📡 8. Asosiy API Endpointlar Spetsifikatsiyasi

Barcha so'rovlar API Gateway (`http://localhost:8000/api/v1/`) orqali yuboriladi:

### 🔑 Autentifikatsiya va Foydalanuvchilar (`/api/v1/auth/` va `/api/v1/users/`)
- `POST /api/v1/auth/register/` — Yangi foydalanuvchini ro'yxatdan o'tkazish.
- `POST /api/v1/auth/login/` — Tizimga kirish va JWT tokenlarni olish (Access & Refresh).
- `POST /api/v1/auth/refresh/` — Access tokenni yangilash.
- `POST /api/v1/auth/password-reset/` — Parolni tiklash so'rovi (SMS/Email kod).
- `GET /api/v1/users/me/` — Joriy foydalanuvchi profil ma'lumotlari.
- `POST /api/v1/users/verify-phone/` — Telefon raqamni kod orqali tasdiqlash.

### 🎭 Tadbirlar va Zallar (`/api/v1/events/`)
- `GET /api/v1/events/` — Barcha e'lon qilingan tadbirlar ro'yxati (filtrlar bilan: toifa, sana, shahar).
- `GET /api/v1/events/upcoming/` — Yaqinlashib kelayotgan tadbirlar.
- `GET /api/v1/events/popular/` — Ommabop tadbirlar.
- `GET /api/v1/events/<uuid>/` — Aniq bir tadbirning to'liq tafsilotlari.
- `GET /api/v1/events/venues/` — Bino va konsert zallari ro'yxati.
- `GET /api/v1/events/halls/<hall_id>/seats/` — Zaldagi barcha o'rinlar sxemasi va narxlari.

### 🎟️ Band Qilish va Chiptalar (`/api/v1/bookings/` va `/api/v1/tickets/`)
- `POST /api/v1/bookings/` — O'rinlarni 10 daqiqaga vaqtinchalik band qilish (`reserve`).
- `GET /api/v1/bookings/list/` — Foydalanuvchining barcha buyurtmalari.
- `GET /api/v1/bookings/<uuid>/` — Buyurtma holati va qolgan vaqt hisoblagichi.
- `POST /api/v1/bookings/<uuid>/cancel/` — Buyurtmani bekor qilish va o'rinlarni bo'shatish.
- `GET /api/v1/bookings/availability/<event_id>/` — Tadbirdagi bo'sh, band va sotilgan o'rinlar ro'yxati (Real-time).
- `GET /api/v1/tickets/` — Foydalanuvchining barcha sotib olgan chiptalari.
- `GET /api/v1/tickets/<uuid>/` — Chipta tafsiloti va QR-kod rasmi.
- `POST /api/v1/tickets/verify/` — Kirish nazoratida QR-kodni tekshirish va chiptani bekor qilish (`is_used=True`).

### 💳 To'lovlar (`/api/v1/payments/`)
- `POST /api/v1/payments/process/` — Buyurtma uchun to'lovni amalga oshirish (`booking_id`, `payment_method`, `idempotency_key`).
- `GET /api/v1/payments/<uuid>/` — To'lov tranzaksiyasining natijasi.
- `POST /api/v1/payments/refund/` — To'lovni qaytarish bo'yicha murojaat.
- `POST /api/v1/payments/payme/webhook/` — Payme billing tizimi uchun webhook.
- `POST /api/v1/payments/click/webhook/` — Click billing tizimi uchun webhook.

---

## 📈 9. Xavfsizlik va Ishonchlilik Tamoyillari

1. **Idempotentlik (Idempotency)**: Moliyaviy so'rovlar har doim `idempotency_key` orqali himoyalanadi. Takroriy so'rov yuborilganda hisobdan ikki marta mablag' yechilmaydi.
2. **Kaskadli Xatoliklarni Oldini Olish (Circuit Breaking & Fallback)**: RabbitMQ vaqtincha to'xtab qolgan taqdirda, servislar to'xtab qolmaydi — mahalliy xotira yoki to'g'ridan-to'g'ri HTTP callback zaxira usullari ishga tushadi.
3. **Rolga Asoslangan Ruxsatlar (RBAC)**: API Gateway va mikroxizmatlar darajasida har bir foydalanuvchi huquqi qat'iy tekshiriladi (`Customer`, `Organizer`, `Admin`).
4. **Tranzaksion Yaxlitlik (ACID)**: Joy band qilish va to'lov jarayonlarida PostgreSQL'ning `select_for_update()` va `transaction.atomic()` mexanizmlari yordamida ma'lumotlar yaxlitligi ta'minlanadi.
