/**
 * Resort Booking - Calendar Date Picker + Booking Form
 */

const ROOM_ID = document.getElementById('roomId')?.value;
const PRICE_PER_NIGHT = parseFloat(document.getElementById('pricePerNight')?.value || 0);

let bookedRanges = [];   // [{check_in: 'YYYY-MM-DD', check_out: 'YYYY-MM-DD'}, ...]
let selectedCheckIn = null;
let selectedCheckOut = null;
let calViewYear, calViewMonth;
let selectingStep = 'checkin'; // 'checkin' | 'checkout'

// ── Helpers ──────────────────────────────────────────────────────────────────

function toDateStr(y, m, d) {
    return `${y}-${String(m + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
}

function parseDate(str) {
    const [y, m, d] = str.split('-').map(Number);
    return new Date(y, m - 1, d);
}

function isBooked(dateStr) {
    const d = parseDate(dateStr);
    return bookedRanges.some(r => {
        const ci = parseDate(r.check_in);
        const co = parseDate(r.check_out);
        // A date is unavailable if it falls within [check_in, check_out)
        return d >= ci && d < co;
    });
}

function isPast(dateStr) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    return parseDate(dateStr) < today;
}

function todayStr() {
    const t = new Date();
    return toDateStr(t.getFullYear(), t.getMonth(), t.getDate());
}

function rangeHasBookedDates(ciStr, coStr) {
    const ci = parseDate(ciStr);
    const co = parseDate(coStr);
    return bookedRanges.some(r => {
        const rci = parseDate(r.check_in);
        const rco = parseDate(r.check_out);
        return ci < rco && co > rci;
    });
}

// ── Calendar Render ───────────────────────────────────────────────────────────

function renderCalendar() {
    const display = document.getElementById('calMonthsDisplay');
    const grids = document.getElementById('calendarGrids');
    if (!display || !grids) return;

    const months = [
        { year: calViewYear, month: calViewMonth },
        { year: calViewMonth === 11 ? calViewYear + 1 : calViewYear, month: (calViewMonth + 1) % 12 }
    ];

    display.innerHTML = months.map(m =>
        `<span>${new Date(m.year, m.month).toLocaleString('default', { month: 'long', year: 'numeric' })}</span>`
    ).join('');

    grids.innerHTML = months.map(({ year, month }) => buildMonthGrid(year, month)).join('');

    // Attach click handlers
    grids.querySelectorAll('.cal-day[data-date]').forEach(cell => {
        cell.addEventListener('click', () => handleDayClick(cell.dataset.date));
        cell.addEventListener('mouseenter', () => handleDayHover(cell.dataset.date));
    });

    grids.addEventListener('mouseleave', () => {
        hoverDate = null;
        grids.querySelectorAll('.cal-hover-range').forEach(c => c.classList.remove('cal-hover-range'));
    });
}

function buildMonthGrid(year, month) {
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const firstDay = new Date(year, month, 1).getDay(); // 0=Sun
    const today = todayStr();

    let html = `<div class="cal-month">`;
    html += `<div class="cal-weekdays">`;
    ['Su','Mo','Tu','We','Th','Fr','Sa'].forEach(d => { html += `<div class="cal-wday">${d}</div>`; });
    html += `</div><div class="cal-days">`;

    // Empty cells before first day
    for (let i = 0; i < firstDay; i++) {
        html += `<div class="cal-day cal-empty"></div>`;
    }

    for (let d = 1; d <= daysInMonth; d++) {
        const dateStr = toDateStr(year, month, d);
        const past = isPast(dateStr);
        const booked = isBooked(dateStr);
        const disabled = past || booked;

        let cls = 'cal-day';
        if (disabled) cls += ' cal-disabled';
        if (dateStr === today) cls += ' cal-today';
        if (dateStr === selectedCheckIn) cls += ' cal-checkin';
        if (dateStr === selectedCheckOut) cls += ' cal-checkout';

        // Highlight range
        if (selectedCheckIn && selectedCheckOut) {
            const ci = parseDate(selectedCheckIn);
            const co = parseDate(selectedCheckOut);
            const cur = parseDate(dateStr);
            if (cur > ci && cur < co) cls += ' cal-inrange';
        }

        const title = booked ? 'Unavailable' : past ? 'Past date' : '';
        html += `<div class="${cls}" data-date="${dateStr}" ${disabled ? '' : `title="${title}"`}>${d}</div>`;
    }

    html += `</div></div>`;
    return html;
}

function handleDayClick(dateStr) {
    if (isPast(dateStr) || isBooked(dateStr)) return;

    if (selectingStep === 'checkin') {
        selectedCheckIn = dateStr;
        selectedCheckOut = null;
        selectingStep = 'checkout';
    } else {
        if (dateStr <= selectedCheckIn) {
            // Clicked before or same as check-in — restart
            selectedCheckIn = dateStr;
            selectedCheckOut = null;
            selectingStep = 'checkout';
        } else if (rangeHasBookedDates(selectedCheckIn, dateStr)) {
            showCalMessage('⚠️ Your selected range includes unavailable dates. Please choose different dates.', 'warn');
            return;
        } else {
            selectedCheckOut = dateStr;
            selectingStep = 'checkin';
        }
    }

    updateHiddenInputs();
    updateSelectedDatesLabel();
    updateTotal();
    renderCalendar();
}

let hoverDate = null;

function handleDayHover(dateStr) {
    if (selectingStep !== 'checkout' || !selectedCheckIn) return;
    if (isPast(dateStr) || isBooked(dateStr)) return;
    if (dateStr === hoverDate) return;
    hoverDate = dateStr;

    // Preview range highlight
    document.querySelectorAll('.cal-day').forEach(cell => {
        cell.classList.remove('cal-hover-range');
    });

    if (dateStr > selectedCheckIn) {
        document.querySelectorAll('.cal-day[data-date]').forEach(cell => {
            const d = cell.dataset.date;
            if (d > selectedCheckIn && d < dateStr) {
                cell.classList.add('cal-hover-range');
            }
        });
    }
}

function updateSelectedDatesLabel() {
    const ciLabel = document.getElementById('calCheckInLabel');
    const coLabel = document.getElementById('calCheckOutLabel');
    if (ciLabel) ciLabel.textContent = selectedCheckIn ? `Check-in: ${formatDisplayDate(selectedCheckIn)}` : 'Check-in: —';
    if (coLabel) coLabel.textContent = selectedCheckOut ? `Check-out: ${formatDisplayDate(selectedCheckOut)}` : (selectingStep === 'checkout' ? 'Check-out: pick a date' : 'Check-out: —');

    // Update step indicators
    const s1 = document.getElementById('stepCheckin');
    const s2 = document.getElementById('stepCheckout');
    const v1 = document.getElementById('stepCheckinVal');
    const v2 = document.getElementById('stepCheckoutVal');

    if (s1 && s2) {
        s1.className = 'cal-step' + (selectedCheckIn ? ' done' : ' active');
        s2.className = 'cal-step' + (selectedCheckOut ? ' done' : (selectingStep === 'checkout' ? ' active' : ''));
    }
    if (v1) v1.textContent = selectedCheckIn ? formatDisplayDate(selectedCheckIn) : 'Click a date';
    if (v2) v2.textContent = selectedCheckOut ? formatDisplayDate(selectedCheckOut) : (selectingStep === 'checkout' ? '← Now pick check-out' : 'Pick after check-in');
}

function formatDisplayDate(str) {
    return parseDate(str).toLocaleDateString('en-PH', { month: 'short', day: 'numeric', year: 'numeric' });
}

function showCalMessage(msg, type = 'warn') {
    let el = document.getElementById('calMessage');
    if (!el) {
        el = document.createElement('div');
        el.id = 'calMessage';
        document.querySelector('.calendar-wrapper').appendChild(el);
    }
    el.className = `cal-message cal-message-${type}`;
    el.textContent = msg;
    setTimeout(() => { el.textContent = ''; }, 4000);
}

// ── Hidden inputs + total ─────────────────────────────────────────────────────

function updateHiddenInputs() {
    const ci = document.getElementById('checkIn');
    const co = document.getElementById('checkOut');
    if (ci) ci.value = selectedCheckIn || '';
    if (co) co.value = selectedCheckOut || '';
}

function updateTotal() {
    const totalEl = document.getElementById('totalPrice');
    if (!totalEl) return;

    if (selectedCheckIn && selectedCheckOut) {
        const nights = Math.round(
            (parseDate(selectedCheckOut) - parseDate(selectedCheckIn)) / (1000 * 60 * 60 * 24)
        );
        if (nights > 0) {
            const total = nights * PRICE_PER_NIGHT;
            totalEl.textContent = total.toLocaleString('en-PH', { minimumFractionDigits: 2 });
            return;
        }
    }
    totalEl.textContent = '0.00';
}

// ── CSRF ──────────────────────────────────────────────────────────────────────

function getCookie(name) {
    let val = null;
    if (document.cookie) {
        document.cookie.split(';').forEach(c => {
            c = c.trim();
            if (c.startsWith(name + '=')) val = decodeURIComponent(c.slice(name.length + 1));
        });
    }
    return val;
}

// ── Form Submit ───────────────────────────────────────────────────────────────

function showMessage(text, type) {
    const el = document.getElementById('bookingMessage');
    if (!el) return;
    el.className = type;
    el.textContent = text;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

document.getElementById('bookingForm')?.addEventListener('submit', async function (e) {
    e.preventDefault();

    if (!selectedCheckIn || !selectedCheckOut) {
        showMessage('Please select your check-in and check-out dates on the calendar.', 'error');
        return;
    }

    const nights = Math.round(
        (parseDate(selectedCheckOut) - parseDate(selectedCheckIn)) / (1000 * 60 * 60 * 24)
    );
    if (nights <= 0) {
        showMessage('Check-out must be after check-in.', 'error');
        return;
    }

    const totalPrice = nights * PRICE_PER_NIGHT;
    const submitBtn = this.querySelector('button[type="submit"]');
    submitBtn.textContent = 'Processing...';
    submitBtn.disabled = true;

    const bookingData = {
        room_id: document.getElementById('roomId').value,
        guest_name: document.getElementById('guestName').value,
        guest_email: document.getElementById('guestEmail').value,
        guest_phone: document.getElementById('guestPhone').value,
        check_in: selectedCheckIn,
        check_out: selectedCheckOut,
        guests: document.getElementById('guests').value,
        total_price: totalPrice,
        special_requests: document.getElementById('specialRequests').value
    };

    try {
        const response = await fetch('/api/bookings/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken'),
            },
            body: JSON.stringify(bookingData)
        });

        const result = await response.json();

        if (result.success) {
            showMessage(
                `✅ Reservation confirmed! Your Reservation ID is #${result.booking_id}. We will contact you shortly at ${bookingData.guest_phone}.`,
                'success'
            );
            // Reset
            selectedCheckIn = null;
            selectedCheckOut = null;
            selectingStep = 'checkin';
            updateHiddenInputs();
            updateSelectedDatesLabel();
            updateTotal();
            renderCalendar();
            document.getElementById('bookingForm').reset();
        } else {
            showMessage(`❌ Error: ${result.error}`, 'error');
        }
    } catch (err) {
        showMessage('❌ An error occurred. Please try again or call 09399021473.', 'error');
    } finally {
        submitBtn.textContent = 'Confirm Reservation';
        submitBtn.disabled = false;
    }
});

// ── Init ──────────────────────────────────────────────────────────────────────

async function initCalendar() {
    const now = new Date();
    calViewYear = now.getFullYear();
    calViewMonth = now.getMonth();

    // Fetch booked dates
    try {
        const res = await fetch(`/rooms/${ROOM_ID}/booked-dates/`);
        const data = await res.json();
        bookedRanges = data.booked_ranges || [];
    } catch (e) {
        bookedRanges = [];
    }

    renderCalendar();
    updateSelectedDatesLabel();

    document.getElementById('calPrev')?.addEventListener('click', () => {
        if (calViewMonth === 0) { calViewMonth = 11; calViewYear--; }
        else calViewMonth--;
        renderCalendar();
    });

    document.getElementById('calNext')?.addEventListener('click', () => {
        if (calViewMonth === 11) { calViewMonth = 0; calViewYear++; }
        else calViewMonth++;
        renderCalendar();
    });
}

if (document.getElementById('calendarGrids')) {
    initCalendar();
}
