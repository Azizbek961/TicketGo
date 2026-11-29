/**
 * TicketGo - Interactive Seat Map Controller
 * Visual Seat Map with Real-Time Locking & Concurrency Protection
 * Colors: Green = Available, Red = Booked, Yellow = Temporarily Reserved, Blue = Selected
 */

class SeatMapController {
  constructor(containerId, summaryId) {
    this.container = document.getElementById(containerId);
    this.summaryContainer = document.getElementById(summaryId);
    this.hoverBanner = document.getElementById('seatHoverBanner');
    this.eventId = null;
    this.hallId = null;
    this.hallData = null;
    this.selectedSeats = new Map(); // seatId -> seatObject
    this.bookedSeats = new Set();
    this.reservedSeats = new Set();
    this.pollInterval = null;
    this.zoomLevel = 1.0;
  }

  async init(eventId) {
    this.eventId = eventId;
    this.setupZoomControls();
    try {
      // 1. Fetch Event Details to get Hall ID
      const event = await apiRequest(`/events/${eventId}/`);
      this.hallId = (event.hall && event.hall.id) ? event.hall.id : (event.hall_id || event.hall);

      // 2. Fetch Visual Seat Layout from Event Service
      this.hallData = await apiRequest(`/events/halls/${this.hallId}/seats/`);

      // 3. Fetch Real-time Seat Availability from Booking Service
      await this.refreshAvailability();

      // 4. Render Seat Map
      this.render();

      // 5. Start real-time polling every 5 seconds to sync lock states
      this.startPolling();
    } catch (err) {
      showToast(`Failed loading seat map: ${err.message}`, 'danger');
    }
  }

  setupZoomControls() {
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const zoomResetBtn = document.getElementById('zoomResetBtn');

    if (zoomInBtn) {
      zoomInBtn.addEventListener('click', () => {
        if (this.zoomLevel < 1.35) {
          this.zoomLevel = Math.round((this.zoomLevel + 0.1) * 10) / 10;
          this.applyZoom();
        }
      });
    }
    if (zoomOutBtn) {
      zoomOutBtn.addEventListener('click', () => {
        if (this.zoomLevel > 0.75) {
          this.zoomLevel = Math.round((this.zoomLevel - 0.1) * 10) / 10;
          this.applyZoom();
        }
      });
    }
    if (zoomResetBtn) {
      zoomResetBtn.addEventListener('click', () => {
        this.zoomLevel = 1.0;
        this.applyZoom();
      });
    }
  }

  applyZoom() {
    if (this.container) {
      this.container.style.transform = `scale(${this.zoomLevel})`;
    }
    const zoomText = document.getElementById('zoomLevelText');
    if (zoomText) {
      zoomText.textContent = `${Math.round(this.zoomLevel * 100)}%`;
    }
  }

  async refreshAvailability() {
    try {
      const avail = await apiRequest(`/bookings/availability/${this.eventId}/`);
      this.bookedSeats = new Set(avail.booked_seats || []);
      this.reservedSeats = new Set(avail.reserved_seats || []);
      this.updateSeatVisualClasses();
    } catch (err) {
      console.warn("Could not sync live seat availability:", err);
    }
  }

  startPolling() {
    if (this.pollInterval) clearInterval(this.pollInterval);
    this.pollInterval = setInterval(() => this.refreshAvailability(), 5000);
  }

  destroy() {
    if (this.pollInterval) clearInterval(this.pollInterval);
  }

  render() {
    if (!this.container || !this.hallData) return;
    this.container.innerHTML = '';

    const rows = this.hallData.rows || {};

    // Sort rows numerically: 1, 2, ..., 20
    const sortedRowKeys = Object.keys(rows).sort((a, b) => {
      const numA = parseInt(a, 10);
      const numB = parseInt(b, 10);
      if (!isNaN(numA) && !isNaN(numB)) return numA - numB;
      return a.localeCompare(b, undefined, { numeric: true });
    });

    if (sortedRowKeys.length === 0) {
      this.container.innerHTML = '<div class="text-center py-5 text-muted">Zal o\'rindiqlari topilmadi.</div>';
      return;
    }

    // Determine max seats per row across the hall for width/column numbers
    let maxSeatNum = 0;
    sortedRowKeys.forEach(r => {
      (rows[r] || []).forEach(s => {
        if (s.seat_number > maxSeatNum) maxSeatNum = s.seat_number;
      });
    });

    const hasCenterAisle = maxSeatNum >= 14;
    const aisleSplitPoint = Math.ceil(maxSeatNum / 2);

    // 1. Column Numbers Header across top
    const colHeader = document.createElement('div');
    colHeader.className = 'seat-column-header';

    const leftSpacer = document.createElement('div');
    leftSpacer.className = 'col-header-spacer';
    colHeader.appendChild(leftSpacer);

    for (let c = 1; c <= maxSeatNum; c++) {
      const colNum = document.createElement('div');
      colNum.className = 'col-header-number';
      colNum.textContent = c;
      colNum.title = `${c}-o'rindiq ustuni`;
      colHeader.appendChild(colNum);

      if (hasCenterAisle && c === aisleSplitPoint) {
        const aisleSpacer = document.createElement('div');
        aisleSpacer.className = 'seat-aisle';
        colHeader.appendChild(aisleSpacer);
      }
    }

    const rightSpacer = document.createElement('div');
    rightSpacer.className = 'col-header-spacer';
    colHeader.appendChild(rightSpacer);

    this.container.appendChild(colHeader);

    // 2. Render Each Row 1 to 20
    let currentTier = null;
    sortedRowKeys.forEach(rowKey => {
      const rowSeats = rows[rowKey] || [];
      const rowNum = parseInt(rowKey, 10);

      // Sektor / Tier Divider Banners
      let rowTier = null;
      if (!isNaN(rowNum)) {
        if (rowNum <= 4) rowTier = 'VIP';
        else if (rowNum <= 14) rowTier = 'Standard';
        else rowTier = 'Economy';
      } else {
        rowTier = rowSeats[0]?.seat_type || 'Standard';
      }

      if (rowTier !== currentTier) {
        currentTier = rowTier;
        const tierBadge = document.createElement('div');
        tierBadge.className = 'tier-section-badge';
        const tierClass = rowTier.toLowerCase();
        let tierLabel = '';
        if (rowTier === 'VIP') tierLabel = '🌟 VIP SEKTOR (1-4 qatorlar — 150,000 UZS)';
        else if (rowTier === 'Standard') tierLabel = '🎯 STANDART PARTER (5-14 qatorlar — 100,000 UZS)';
        else tierLabel = '🎟️ EKONOM AMFITEATR (15-20 qatorlar — 70,000 UZS)';

        tierBadge.innerHTML = `
          <div class="tier-line"></div>
          <span class="tier-chip ${tierClass}">${tierLabel}</span>
          <div class="tier-line"></div>
        `;
        this.container.appendChild(tierBadge);
      }

      const rowEl = document.createElement('div');
      rowEl.className = 'seat-row';

      // Left Row Label
      const leftLabel = document.createElement('div');
      leftLabel.className = 'row-label left';
      leftLabel.textContent = isNaN(rowNum) ? rowKey : `${rowNum}-qator`;
      rowEl.appendChild(leftLabel);

      // Seats in Row
      rowSeats.sort((a, b) => a.seat_number - b.seat_number).forEach(seat => {
        const seatBtn = document.createElement('div');
        seatBtn.className = 'seat';
        seatBtn.id = `seat-${seat.id}`;
        seatBtn.setAttribute('data-seat-id', seat.id);
        seatBtn.textContent = seat.seat_number;
        seatBtn.title = `Qator ${seat.row_number}, O'rin ${seat.seat_number} - ${seat.seat_type} (${formatUZS(seat.price)})`;

        // Apply visual state
        this.applySeatState(seatBtn, seat.id);

        // Hover & Click events
        seatBtn.addEventListener('mouseenter', () => this.onSeatHover(seat));
        seatBtn.addEventListener('mouseleave', () => this.onSeatLeave());
        seatBtn.addEventListener('click', () => this.toggleSeat(seat));

        rowEl.appendChild(seatBtn);

        // Center Aisle Walkway
        if (hasCenterAisle && seat.seat_number === aisleSplitPoint) {
          const aisleEl = document.createElement('div');
          aisleEl.className = 'seat-aisle';
          aisleEl.title = 'Markaziy yo\'lak';
          rowEl.appendChild(aisleEl);
        }
      });

      // Right Row Label
      const rightLabel = document.createElement('div');
      rightLabel.className = 'row-label right';
      rightLabel.textContent = isNaN(rowNum) ? rowKey : `${rowNum}-qator`;
      rowEl.appendChild(rightLabel);

      this.container.appendChild(rowEl);
    });

    this.renderSummary();
  }

  onSeatHover(seat) {
    if (!this.hoverBanner) return;
    const isSelected = this.selectedSeats.has(seat.id);
    const isBooked = this.bookedSeats.has(seat.id);
    const isReserved = this.reservedSeats.has(seat.id);

    let statusBadge = '<span class="badge bg-success">Bo\'sh (Tanlash mumkin)</span>';
    if (isSelected) statusBadge = '<span class="badge bg-primary">Siz tanladingiz</span>';
    else if (isBooked) statusBadge = '<span class="badge bg-danger">Sotilgan</span>';
    else if (isReserved) statusBadge = '<span class="badge bg-warning text-dark">Vaqtincha band (10 daqiqa)</span>';

    this.hoverBanner.innerHTML = `
      <div class="d-flex align-items-center gap-3">
        <span class="fs-6 fw-bold text-primary">
          <i class="bi bi-geo-alt-fill me-1"></i>${seat.row_number}-qator, ${seat.seat_number}-o'rin
        </span>
        <span class="badge border bg-light text-dark">${seat.seat_type}</span>
        <span class="fw-bold text-success">${formatUZS(seat.price)}</span>
      </div>
      <div>${statusBadge}</div>
    `;
  }

  onSeatLeave() {
    if (!this.hoverBanner) return;
    if (this.selectedSeats.size > 0) {
      this.hoverBanner.innerHTML = `
        <span><i class="bi bi-check2-circle text-primary me-2"></i>Jami <strong>${this.selectedSeats.size} ta</strong> o'rindiq tanlandi</span>
        <span class="text-muted small">O'ng tomondagi panelda davom eting</span>
      `;
    } else {
      this.hoverBanner.innerHTML = `
        <span><i class="bi bi-cursor-fill text-primary me-2"></i>Kerakli o'rindiq ustiga olib boring yoki bosing</span>
        <span class="text-muted small">Maksimal 8 ta chipta</span>
      `;
    }
  }

  applySeatState(seatEl, seatId) {
    seatEl.className = 'seat';
    if (this.selectedSeats.has(seatId)) {
      seatEl.classList.add('selected'); // Blue
    } else if (this.bookedSeats.has(seatId)) {
      seatEl.classList.add('booked');   // Red
    } else if (this.reservedSeats.has(seatId)) {
      seatEl.classList.add('reserved'); // Yellow
    } else {
      seatEl.classList.add('available');// Green
    }
  }

  updateSeatVisualClasses() {
    document.querySelectorAll('.seat').forEach(el => {
      const seatId = el.getAttribute('data-seat-id');
      if (seatId) {
        // If a previously selected seat is suddenly booked or reserved by another person, deselect it
        if (this.selectedSeats.has(seatId) && (this.bookedSeats.has(seatId) || this.reservedSeats.has(seatId))) {
          this.selectedSeats.delete(seatId);
          showToast(`Seat ${seatId} was just reserved by another user.`, 'warning');
          this.renderSummary();
        }
        this.applySeatState(el, seatId);
      }
    });
  }

  toggleSeat(seat) {
    const seatId = seat.id;

    // Reject clicking booked or temporarily reserved seats
    if (this.bookedSeats.has(seatId)) {
      showToast('This seat is already booked.', 'danger');
      return;
    }
    if (this.reservedSeats.has(seatId)) {
      showToast('This seat is currently held by another customer.', 'warning');
      return;
    }

    if (this.selectedSeats.has(seatId)) {
      this.selectedSeats.delete(seatId);
    } else {
      if (this.selectedSeats.size >= 8) {
        showToast('Maximum 8 seats can be selected per booking.', 'warning');
        return;
      }
      this.selectedSeats.set(seatId, seat);
    }

    const seatEl = document.getElementById(`seat-${seatId}`);
    if (seatEl) this.applySeatState(seatEl, seatId);

    this.renderSummary();
  }

  removeSeat(seatId) {
    this.selectedSeats.delete(seatId);
    const seatEl = document.getElementById(`seat-${seatId}`);
    if (seatEl) this.applySeatState(seatEl, seatId);
    this.renderSummary();
  }

  renderSummary() {
    if (!this.summaryContainer) return;

    if (this.selectedSeats.size === 0) {
      this.summaryContainer.innerHTML = `
        <div class="text-center py-4 text-muted">
          <i class="bi bi-grid-3x3-gap fs-1 mb-2"></i>
          <p class="mb-0">Please click on seats in the map to select your tickets.</p>
        </div>
      `;
      return;
    }

    let totalPrice = 0;
    let seatsHtml = '';

    this.selectedSeats.forEach(seat => {
      totalPrice += parseFloat(seat.price);
      seatsHtml += `
        <div class="d-flex justify-content-between align-items-center mb-2 p-2 rounded bg-light border">
          <div>
            <strong>Row ${seat.row_number}, Seat ${seat.seat_number}</strong>
            <div class="small text-muted">${seat.seat_type} - ${formatUZS(seat.price)}</div>
          </div>
          <button class="btn btn-sm btn-outline-danger" onclick="seatMap.removeSeat('${seat.id}')">
            <i class="bi bi-x"></i>
          </button>
        </div>
      `;
    });

    this.summaryContainer.innerHTML = `
      <div class="mb-3">
        <h6 class="fw-bold mb-2">Selected Seats (${this.selectedSeats.size})</h6>
        ${seatsHtml}
      </div>
      <div class="d-flex justify-content-between align-items-center py-2 border-top border-bottom mb-3">
        <span class="fw-bold">Total:</span>
        <span class="fs-5 fw-bold text-primary">${formatUZS(totalPrice)}</span>
      </div>
      <button id="checkoutBtn" class="btn btn-primary w-100 py-2 fw-bold shadow">
        <i class="bi bi-lock-fill me-1"></i> Lock Seats & Continue
      </button>
    `;

    document.getElementById('checkoutBtn').addEventListener('click', () => this.proceedToCheckout());
  }

  async proceedToCheckout() {
    const user = Auth.getUser();
    if (!user) {
      showToast('Please log in to reserve your seats.', 'info');
      window.location.href = `/login/?next=/events/${this.eventId}/seats/`;
      return;
    }

    if (this.selectedSeats.size === 0) {
      showToast('Please select at least one seat.', 'warning');
      return;
    }

    const checkoutBtn = document.getElementById('checkoutBtn');
    if (checkoutBtn) {
      checkoutBtn.disabled = true;
      checkoutBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span> Reserving Seats...';
    }

    const seatsPayload = Array.from(this.selectedSeats.values()).map(s => ({
      seat_id: s.id,
      row_number: s.row_number,
      seat_number: s.seat_number,
      seat_type: s.seat_type,
      price: s.price,
    }));

    try {
      // Call Booking Service via Gateway
      const reservation = await apiRequest('/bookings/', 'POST', {
        user_id: user.id,
        event_id: this.eventId,
        seats: seatsPayload,
      });

      showToast('Seats temporarily reserved for 10 minutes!', 'success');
      // Redirect to Booking Confirmation / Payment
      setTimeout(() => {
        window.location.href = `/bookings/${reservation.id}/confirm/`;
      }, 800);
    } catch (err) {
      showToast(`Reservation failed: ${err.message}`, 'danger');
      if (checkoutBtn) {
        checkoutBtn.disabled = false;
        checkoutBtn.innerHTML = '<i class="bi bi-lock-fill me-1"></i> Lock Seats & Continue';
      }
      this.refreshAvailability();
    }
  }
}
