/**
 * TicketGo Platform Client-Side Application
 * Multi-language support (UZ, RU, EN), Theme toggle, API Gateway Client & Auth State
 */

const API_BASE = '/api/v1';

// ==============================================================================
// 1. Multi-Language Translations (Uzbek, Russian, English)
// ==============================================================================
const translations = {
  en: {
    brand_subtitle: "Your Premier Entertainment Ticket Platform",
    nav_events: "Events",
    nav_concerts: "Concerts",
    nav_movies: "Cinema",
    nav_theatre: "Theatre",
    nav_my_tickets: "My Tickets",
    nav_organizer: "Organizer Panel",
    nav_admin: "Admin Panel",
    nav_login: "Login",
    nav_register: "Register",
    nav_logout: "Logout",
    hero_title: "Discover Unforgettable Experiences in Uzbekistan",
    hero_sub: "Book tickets for the biggest concerts, movies, theatre shows, and comedy events with instant QR passes.",
    search_placeholder: "Search events, artists, venues...",
    search_btn: "Find Events",
    cat_all: "All Categories",
    cat_concert: "Concerts",
    cat_cinema: "Cinema Movies",
    cat_theatre: "Theatre",
    cat_comedy: "Comedy",
    cat_sports: "Sports",
    popular_title: "Popular & Featured Events",
    upcoming_title: "Upcoming Shows",
    stage_screen: "STAGE / SCREEN",
    seat_available: "Available",
    seat_booked: "Booked",
    seat_reserved: "Reserved (10m hold)",
    seat_selected: "Selected",
    selected_seats: "Selected Seats",
    total_price: "Total Price",
    btn_proceed_booking: "Hold Seats & Continue",
    btn_pay_now: "Complete Secure Payment",
    booking_timer_msg: "Seats reserved! Complete payment within:",
    ticket_qr_msg: "Scan at venue gate for entry",
    payment_method: "Select Payment Method",
  },
  uz: {
    brand_subtitle: "O'zbekistondagi eng yirik chiptalar platformasi",
    nav_events: "Tadbirlar",
    nav_concerts: "Konsertlar",
    nav_movies: "Kinolar",
    nav_theatre: "Teatr",
    nav_my_tickets: "Chiptalarim",
    nav_organizer: "Tashkilotchi",
    nav_admin: "Admin Panel",
    nav_login: "Kirish",
    nav_register: "Ro'yxatdan o'tish",
    nav_logout: "Chiqish",
    hero_title: "O'zbekistondagi unutilmas tadbirlarni kashf eting",
    hero_sub: "Eng yirik konsertlar, kinolar, teatr spektakllari va stendap shoularga QR chiptalarni onlayn xarid qiling.",
    search_placeholder: "Tadbir, san'atkor yoki joy nomi...",
    search_btn: "Qidirish",
    cat_all: "Barcha toifalar",
    cat_concert: "Konsertlar",
    cat_cinema: "Kino filmlar",
    cat_theatre: "Teatr",
    cat_comedy: "Stendap",
    cat_sports: "Sport",
    popular_title: "Ommabop va tavsiya etilgan tadbirlar",
    upcoming_title: "Yaqinlashib kelayotgan shoular",
    stage_screen: "SAHNA / EKRAN",
    seat_available: "Bo'sh",
    seat_booked: "Band qilingan",
    seat_reserved: "Vaqtincha band (10 daqiqa)",
    seat_selected: "Tanlangan",
    selected_seats: "Tanlangan o'rinlar",
    total_price: "Jami summa",
    btn_proceed_booking: "O'rinlarni band qilish va davom etish",
    btn_pay_now: "To'lovni amalga oshirish",
    booking_timer_msg: "O'rinlar saqlandi! To'lov uchun qolgan vaqt:",
    ticket_qr_msg: "Kirishda QR kodni ko'rsating",
    payment_method: "To'lov tizimini tanlang",
  },
  ru: {
    brand_subtitle: "Ведущая билетная платформа Узбекистана",
    nav_events: "События",
    nav_concerts: "Концерты",
    nav_movies: "Кино",
    nav_theatre: "Театр",
    nav_my_tickets: "Мои билеты",
    nav_organizer: "Организатор",
    nav_admin: "Админ-панель",
    nav_login: "Вход",
    nav_register: "Регистрация",
    nav_logout: "Выход",
    hero_title: "Откройте яркие события и шоу в Узбекистане",
    hero_sub: "Покупайте билеты на концерты, кинопремьеры, театры и стендап с мгновенными QR-билетами.",
    search_placeholder: "Поиск событий, артистов, площадок...",
    search_btn: "Найти",
    cat_all: "Все категории",
    cat_concert: "Концерты",
    cat_cinema: "Кино",
    cat_theatre: "Театр",
    cat_comedy: "Стендап",
    cat_sports: "Спорт",
    popular_title: "Популярные события",
    upcoming_title: "Ближайшие шоу",
    stage_screen: "СЦЕНА / ЭКРАН",
    seat_available: "Свободно",
    seat_booked: "Занято",
    seat_reserved: "В брони (10 мин)",
    seat_selected: "Выбрано",
    selected_seats: "Выбранные места",
    total_price: "Итого к оплате",
    btn_proceed_booking: "Забронировать и продолжить",
    btn_pay_now: "Оплатить заказ",
    booking_timer_msg: "Места заблокированы! Оплатите в течение:",
    ticket_qr_msg: "Предъявите QR-код на входе",
    payment_method: "Выберите способ оплаты",
  }
};

let currentLang = localStorage.getItem('ticketgo_lang') || 'en';

function setLanguage(lang) {
  if (!translations[lang]) lang = 'en';
  currentLang = lang;
  localStorage.setItem('ticketgo_lang', lang);
  
  // Update all DOM elements with data-i18n
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (translations[lang][key]) {
      if (el.tagName === 'INPUT' && el.getAttribute('placeholder')) {
        el.setAttribute('placeholder', translations[lang][key]);
      } else {
        el.textContent = translations[lang][key];
      }
    }
  });

  const langSelect = document.getElementById('langSelect');
  if (langSelect) langSelect.value = lang;
}

// ==============================================================================
// 2. Dark / Light Mode Toggle
// ==============================================================================
function initTheme() {
  const savedTheme = localStorage.getItem('ticketgo_theme') || 'light';
  document.documentElement.setAttribute('data-bs-theme', savedTheme);
  updateThemeIcon(savedTheme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-bs-theme') || 'light';
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-bs-theme', next);
  localStorage.setItem('ticketgo_theme', next);
  updateThemeIcon(next);
}

function updateThemeIcon(theme) {
  const icon = document.getElementById('themeIcon');
  if (icon) {
    icon.className = theme === 'dark' ? 'bi bi-sun-fill text-warning' : 'bi bi-moon-stars-fill';
  }
}

// ==============================================================================
// 3. User Authentication State & Storage
// ==============================================================================
const Auth = {
  getAccessToken() {
    return localStorage.getItem('ticketgo_access_token');
  },
  getUser() {
    const raw = localStorage.getItem('ticketgo_user');
    try {
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },
  setAuth(tokens, user) {
    if (tokens && tokens.access) {
      localStorage.setItem('ticketgo_access_token', tokens.access);
      localStorage.setItem('ticketgo_refresh_token', tokens.refresh);
    }
    if (user) {
      localStorage.setItem('ticketgo_user', JSON.stringify(user));
    }
    this.updateNav();
  },
  logout() {
    localStorage.removeItem('ticketgo_access_token');
    localStorage.removeItem('ticketgo_refresh_token');
    localStorage.removeItem('ticketgo_user');
    window.location.href = '/login/';
  },
  updateNav() {
    const user = this.getUser();
    const guestNav = document.getElementById('guestNav');
    const userNav = document.getElementById('userNav');
    const userGreeting = document.getElementById('userGreeting');
    const userRoleBadge = document.getElementById('userRoleBadge');
    const organizerLink = document.getElementById('organizerLink');
    const adminLink = document.getElementById('adminLink');
    const dropdownUserInfo = document.getElementById('dropdownUserInfo');

    if (user) {
      if (guestNav) {
        guestNav.classList.remove('d-flex');
        guestNav.classList.add('d-none');
        guestNav.style.setProperty('display', 'none', 'important');
      }
      if (userNav) {
        userNav.classList.remove('d-none');
        userNav.classList.add('d-flex');
        userNav.style.setProperty('display', 'flex', 'important');
      }

      const displayName = user.full_name || user.email;
      if (userGreeting) {
        userGreeting.textContent = displayName;
      }

      // Role badge colors and labels
      let roleText = 'Mijoz';
      let roleBadgeClass = 'bg-info-subtle text-info border border-info-subtle';
      if (user.role === 'admin') {
        roleText = '👑 Admin';
        roleBadgeClass = 'bg-danger text-white border-0';
      } else if (user.role === 'organizer') {
        roleText = '🎪 Tashkilotchi';
        roleBadgeClass = 'bg-primary text-white border-0';
      }

      if (userRoleBadge) {
        userRoleBadge.className = `badge rounded-pill ms-1 ${roleBadgeClass}`;
        userRoleBadge.textContent = roleText;
      }

      if (dropdownUserInfo) {
        dropdownUserInfo.innerHTML = `
          <div class="px-3 py-2 border-bottom">
            <div class="fw-bold text-truncate">${displayName}</div>
            <div class="small text-muted text-truncate">${user.email}</div>
            <div class="mt-1"><span class="badge ${roleBadgeClass}">${roleText}</span></div>
          </div>
        `;
      }

      if (organizerLink) {
        organizerLink.style.display = (user.role === 'organizer' || user.role === 'admin') ? 'block' : 'none';
      }
      if (adminLink) {
        adminLink.style.display = (user.role === 'admin') ? 'block' : 'none';
      }
    } else {
      if (guestNav) {
        guestNav.classList.remove('d-none');
        guestNav.classList.add('d-flex');
        guestNav.style.setProperty('display', 'flex', 'important');
      }
      if (userNav) {
        userNav.classList.remove('d-flex');
        userNav.classList.add('d-none');
        userNav.style.setProperty('display', 'none', 'important');
      }
    }
  },
  async syncUser() {
    const token = this.getAccessToken();
    if (!token) return;
    try {
      const profile = await apiRequest('/users/me/');
      if (profile && profile.id) {
        localStorage.setItem('ticketgo_user', JSON.stringify(profile));
        this.updateNav();
      }
    } catch (err) {
      if (err.message && (err.message.includes('401') || err.message.includes('token_not_valid') || err.message.includes('Given token not valid'))) {
        this.logout();
      }
    }
  }
};

// ==============================================================================
// 4. API Request Helper
// ==============================================================================
async function apiRequest(endpoint, method = 'GET', data = null) {
  const headers = {
    'Content-Type': 'application/json',
  };
  const token = Auth.getAccessToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const options = {
    method,
    headers,
  };
  if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
    options.body = JSON.stringify(data);
  }

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(result.error || result.detail || `Request failed with status ${response.status}`);
    }
    return result;
  } catch (err) {
    console.error(`API Error on ${endpoint}:`, err);
    throw err;
  }
}

// Toast Alert
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const toastEl = document.createElement('div');
  toastEl.className = `alert alert-${type} shadow-lg alert-dismissible fade show`;
  toastEl.role = 'alert';
  toastEl.innerHTML = `
    <span>${message}</span>
    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
  `;
  container.appendChild(toastEl);
  setTimeout(() => toastEl.remove(), 4000);
}

// Format Currency
function formatUZS(amount) {
  return new Intl.NumberFormat('uz-UZ').format(amount) + ' UZS';
}

// Initialize on DOM Ready
document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  setLanguage(currentLang);
  Auth.updateNav();
  Auth.syncUser();

  const themeToggle = document.getElementById('themeToggle');
  if (themeToggle) themeToggle.addEventListener('click', toggleTheme);

  const langSelect = document.getElementById('langSelect');
  if (langSelect) {
    langSelect.addEventListener('change', (e) => setLanguage(e.target.value));
  }

  const logoutBtn = document.getElementById('logoutBtn');
  if (logoutBtn) {
    logoutBtn.addEventListener('click', (e) => {
      e.preventDefault();
      Auth.logout();
    });
  }
});
