/* ==========================================================
   BarrioYa — Admin Dashboard JS (v2 · Control Room)
   - JWT auth (window.barrioyaAuth.authFetch)
   - Analytics fetch + Chart.js + count-up animations
   - Live clock, time-based greeting, status pills
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {

  // ── Auth guard ──
  if (!window.barrioyaAuth || !window.barrioyaAuth.requireAuth(['admin', 'comercio'])) {
    return;
  }

  const user = window.barrioyaAuth.getUser();
  const API = (window.API_BASE_URL || '').replace(/\/$/, '');
  const isAdmin = user.rol === 'admin';

  // ── User info en sidebar ──
  const initials = (user.nombre || user.email || '?')
    .split(/\s+/).map(s => s[0]).filter(Boolean).slice(0, 2).join('').toUpperCase() || '·';
  document.getElementById('userAvatar').textContent = initials;
  document.getElementById('userName').textContent = user.nombre || user.email;
  document.getElementById('userRole').textContent = isAdmin
    ? 'BarrioYa · Admin'
    : (user.id_comercio ? `${user.id_comercio} · Comercio` : 'Comercio');

  // ── Welcome banner: greeting + name ──
  const hour = new Date().getHours();
  let greeting = 'Buenas noches';
  if (hour >= 5 && hour < 12) greeting = 'Buenos días';
  else if (hour >= 12 && hour < 19) greeting = 'Buenas tardes';
  document.getElementById('welcomeGreeting').textContent = greeting;
  document.getElementById('welcomeName').textContent = (user.nombre || user.email).split(' ')[0] + ' 👋';
  document.getElementById('welcomeSubtext').textContent = isAdmin
    ? 'Centro de control en tiempo real — ves todos los pedidos del barrio.'
    : `Panel del comercio · ${user.id_comercio || 'sin asignar'}`;

  // ── Live clock ──
  const clockTime = document.getElementById('clockTime');
  const clockDate = document.getElementById('clockDate');
  const dateOpts = { weekday: 'short', day: '2-digit', month: 'short' };
  function tickClock() {
    const now = new Date();
    clockTime.textContent = now.toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' });
    clockDate.textContent = now.toLocaleDateString('es-CO', dateOpts);
  }
  tickClock();
  setInterval(tickClock, 1000);

  // ── Logout ──
  document.getElementById('logoutBtn').addEventListener('click', async () => {
    if (!confirm('¿Cerrar sesión?')) return;
    await window.barrioyaAuth.logout();
    window.location.href = '/admin/login.html';
  });

  // ══════════════════════════════
  // CHART.JS GLOBAL THEME
  // ══════════════════════════════
  if (window.Chart) {
    Chart.defaults.font.family = "'Outfit', sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = '#A1A1AA';
    Chart.defaults.plugins.legend.display = false;
    Chart.defaults.plugins.tooltip.backgroundColor = '#161618';
    Chart.defaults.plugins.tooltip.titleColor = '#F8F8F8';
    Chart.defaults.plugins.tooltip.bodyColor = '#A1A1AA';
    Chart.defaults.plugins.tooltip.borderColor = 'rgba(255,255,255,0.1)';
    Chart.defaults.plugins.tooltip.borderWidth = 1;
    Chart.defaults.plugins.tooltip.padding = 12;
    Chart.defaults.plugins.tooltip.cornerRadius = 10;
    Chart.defaults.plugins.tooltip.titleFont = { weight: '600', size: 12 };
    Chart.defaults.plugins.tooltip.bodyFont = { size: 11 };
    Chart.defaults.plugins.tooltip.displayColors = false;
  }

  // ══════════════════════════════
  // COUNT-UP NUMBERS
  // ══════════════════════════════
  function fmtMoney(n) {
    return '$' + Math.round(n).toLocaleString('es-CO');
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  let toastTimer = null;
  function showToast(title, msg) {
    const toast = document.getElementById('toast');
    const titleEl = document.getElementById('toastTitle');
    const msgEl = document.getElementById('toastMsg');
    if (!toast) return;
    if (titleEl) titleEl.textContent = title;
    if (msgEl) msgEl.textContent = msg;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 3500);
  }

  const toastClose = document.getElementById('toastClose');
  if (toastClose) {
    toastClose.addEventListener('click', () => {
      const toast = document.getElementById('toast');
      if (toast) toast.classList.remove('show');
    });
  }

  function animateCounter(el, target, duration = 1500) {
    const startTime = performance.now();
    const startValue = 0;
    const format = el.dataset.format;

    function frame(now) {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = startValue + (target - startValue) * eased;

      if (format === 'money') {
        el.textContent = fmtMoney(current);
      } else {
        el.textContent = Math.round(current).toLocaleString('es-CO');
      }

      if (progress < 1) requestAnimationFrame(frame);
      else {
        // Final exact value
        el.textContent = format === 'money' ? fmtMoney(target) : Math.round(target).toLocaleString('es-CO');
      }
    }

    requestAnimationFrame(frame);
  }

  // ══════════════════════════════
  // ANALYTICS FETCH + RENDER
  // ══════════════════════════════
  let charts = {};
  let allOrders = [];
  let activeTableFilter = 'all';
  let catalogBusinesses = [];
  let knownOrderIds = new Set();
  let initialOrdersLoaded = false;

  function playNewOrderChime() {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const now = ctx.currentTime;
      [587.33, 880].forEach((freq, idx) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.08, now + idx * 0.12);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.12 + 0.25);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + idx * 0.12);
        osc.stop(now + idx * 0.12 + 0.26);
      });
    } catch (_) { /* ignore audio policy block */ }
  }

  async function fetchAnalytics() {
    if (!isAdmin) {
      // Comercio no tiene acceso a /analytics/summary.
      // Construimos resumen propio desde /api/pedidos (filtrado por backend).
      return null;
    }
    try {
      const r = await window.barrioyaAuth.authFetch(`${API}/api/analytics/summary`);
      if (!r.ok) return null;
      return await r.json();
    } catch { return null; }
  }

  async function fetchOrders() {
    try {
      const r = await window.barrioyaAuth.authFetch(`${API}/api/pedidos`);
      if (!r.ok) return [];
      return await r.json();
    } catch { return []; }
  }

  function summaryFromOrders(orders) {
    // Fallback para rol comercio: calcula resumen desde sus propios pedidos
    let total_revenue = 0;
    const status_dist = { recibido: 0, preparando: 0, enviado: 0, entregado: 0 };
    const productCounter = {};
    const byHour = new Array(24).fill(0);
    const byDayMap = {};
    const now = new Date();
    const cutoff7d = new Date(now); cutoff7d.setDate(cutoff7d.getDate() - 7);
    const cutoff24h = new Date(now); cutoff24h.setHours(cutoff24h.getHours() - 24);

    orders.forEach(o => {
      total_revenue += o.total || 0;
      const est = (o.estado || 'recibido').toLowerCase();
      status_dist[est] = (status_dist[est] || 0) + 1;
      const d = o.fecha_creacion ? new Date(o.fecha_creacion) : null;
      if (d) {
        if (d >= cutoff7d) {
          const k = d.toISOString().slice(0, 10);
          byDayMap[k] = (byDayMap[k] || 0) + (o.total || 0);
        }
        if (d >= cutoff24h) byHour[d.getHours()]++;
      }
      (o.pedido_items || []).forEach(it => {
        const n = it.nombre_item;
        if (n) productCounter[n] = (productCounter[n] || 0) + (it.cantidad || 0);
      });
    });

    const revenue_by_day = [];
    const today = new Date(); today.setHours(0,0,0,0);
    for (let i = 6; i >= 0; i--) {
      const d = new Date(today); d.setDate(d.getDate() - i);
      const k = d.toISOString().slice(0, 10);
      revenue_by_day.push({
        date: k,
        label: d.toLocaleDateString('es-CO', { weekday: 'short', day: '2-digit' }),
        revenue: byDayMap[k] || 0
      });
    }

    const top_products = Object.entries(productCounter)
      .sort((a, b) => b[1] - a[1]).slice(0, 3)
      .map(([name, quantity]) => ({ name, quantity }));

    const total_orders = orders.length;
    const active_orders = total_orders - status_dist.entregado;

    return {
      total_revenue,
      total_orders,
      avg_ticket: total_orders ? Math.round(total_revenue / total_orders) : 0,
      active_orders,
      revenue_by_day,
      orders_by_hour: byHour,
      top_products,
      status_distribution: status_dist
    };
  }

  function renderKPIs(s) {
    const elRev = document.getElementById('kpiRevenue');
    const elOrd = document.getElementById('kpiOrders');
    const elAvg = document.getElementById('kpiAvgTicket');
    const elAct = document.getElementById('kpiActive');

    // Render INMEDIATO con el valor final (evita el race del count-up).
    // La animación luego sobreescribe desde 0 hasta target con ease-out.
    elRev.textContent = fmtMoney(s.total_revenue);
    elOrd.textContent = s.total_orders.toLocaleString('es-CO');
    elAvg.textContent = fmtMoney(s.avg_ticket);
    elAct.textContent = s.active_orders.toLocaleString('es-CO');

    elRev.dataset.target = s.total_revenue;
    elOrd.dataset.target = s.total_orders;
    elAvg.dataset.target = s.avg_ticket;
    elAct.dataset.target = s.active_orders;

    // Pequeño delay para que el "fadeInUp" del card termine antes del count-up
    setTimeout(() => {
      animateCounter(elRev, s.total_revenue);
      animateCounter(elOrd, s.total_orders);
      animateCounter(elAvg, s.avg_ticket);
      animateCounter(elAct, s.active_orders);
    }, 250);

    document.getElementById('kpiRevenueMeta').textContent = `${s.total_orders} pedidos en total`;
    document.getElementById('kpiOrdersMeta').textContent = s.total_orders > 0 ? 'Histórico completo' : 'Sin pedidos aún';

    const weekTotal = s.revenue_by_day.reduce((a, d) => a + d.revenue, 0);
    document.getElementById('weekRevenueTotal').textContent = fmtMoney(weekTotal);

    const trend = s.revenue_by_day.slice(-3).reduce((a,d)=>a+d.revenue,0) -
                  s.revenue_by_day.slice(0,3).reduce((a,d)=>a+d.revenue,0);
    const chip = document.getElementById('weekTrendChip');
    chip.textContent = trend >= 0 ? `↗ ${fmtMoney(Math.abs(trend))}` : `↘ ${fmtMoney(Math.abs(trend))}`;
    chip.className = 'chip ' + (trend >= 0 ? 'chip--success' : '');

    const peakHour = s.orders_by_hour.indexOf(Math.max(...s.orders_by_hour));
    const peakChip = document.getElementById('peakHourChip');
    if (Math.max(...s.orders_by_hour) > 0) {
      peakChip.textContent = `⚡ pico ${peakHour}:00h`;
    } else {
      peakChip.textContent = '⚡ sin actividad 24h';
    }
  }

  function renderRevenueChart(s) {
    const ctx = document.getElementById('chartRevenueByDay').getContext('2d');
    if (charts.revenue) charts.revenue.destroy();

    // Gradient fill
    const gradient = ctx.createLinearGradient(0, 0, 0, 260);
    gradient.addColorStop(0, 'rgba(0, 200, 83, 0.35)');
    gradient.addColorStop(1, 'rgba(0, 200, 83, 0)');

    charts.revenue = new Chart(ctx, {
      type: 'line',
      data: {
        labels: s.revenue_by_day.map(d => d.label),
        datasets: [{
          data: s.revenue_by_day.map(d => d.revenue),
          borderColor: '#00C853',
          backgroundColor: gradient,
          borderWidth: 2.5,
          fill: true,
          tension: 0.4,
          pointRadius: 0,
          pointHoverRadius: 6,
          pointHoverBackgroundColor: '#00E676',
          pointHoverBorderColor: '#070707',
          pointHoverBorderWidth: 2
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { grid: { display: false }, border: { display: false } },
          y: {
            grid: { color: 'rgba(255,255,255,0.04)' },
            border: { display: false },
            ticks: { callback: (v) => '$' + (v >= 1000 ? (v/1000).toFixed(0) + 'k' : v) }
          }
        },
        plugins: {
          tooltip: {
            callbacks: { label: (c) => '  ' + fmtMoney(c.parsed.y) }
          }
        }
      }
    });
  }

  function renderHourlyChart(s) {
    const ctx = document.getElementById('chartOrdersByHour').getContext('2d');
    if (charts.hourly) charts.hourly.destroy();

    const max = Math.max(...s.orders_by_hour, 1);
    const colors = s.orders_by_hour.map(v => v >= max * 0.7 ? '#00C853' : (v > 0 ? '#27272A' : '#1C1C1F'));

    charts.hourly = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: Array.from({length: 24}, (_, i) => `${i}h`),
        datasets: [{
          data: s.orders_by_hour,
          backgroundColor: colors,
          hoverBackgroundColor: '#00E676',
          borderRadius: 4,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: '#71717A', maxRotation: 0, autoSkip: true, maxTicksLimit: 12 } },
          y: { grid: { color: 'rgba(255,255,255,0.04)' }, border: { display: false }, ticks: { precision: 0 } }
        },
        plugins: {
          tooltip: {
            callbacks: {
              title: (items) => `${items[0].label}`,
              label: (c) => `  ${c.parsed.y} pedidos`
            }
          }
        }
      }
    });
  }

  function renderStatusDonut(s) {
    const ctx = document.getElementById('chartStatusDonut').getContext('2d');
    if (charts.donut) charts.donut.destroy();

    const labels = ['Recibido', 'Preparando', 'Enviado', 'Entregado'];
    const keys = ['recibido', 'preparando', 'enviado', 'entregado'];
    const values = keys.map(k => s.status_distribution[k] || 0);
    const colors = ['#3B82F6', '#F59E0B', '#FF6F00', '#00C853'];

    charts.donut = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: labels,
        datasets: [{
          data: values,
          backgroundColor: colors,
          borderColor: '#0F0F11',
          borderWidth: 3,
          hoverOffset: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '72%',
        plugins: {
          tooltip: {
            callbacks: { label: (c) => `  ${c.label}: ${c.parsed}` }
          }
        }
      }
    });

    const total = values.reduce((a, b) => a + b, 0);
    document.getElementById('donutCenterValue').textContent = total;

    // Render legend
    const legend = document.getElementById('statusLegend');
    legend.innerHTML = labels.map((l, i) =>
      `<li style="--legend-color: ${colors[i]}">
         <span>${l}</span>
         <span class="legend-count">${values[i]}</span>
       </li>`
    ).join('');
  }

  function renderPodium(s) {
    const top = s.top_products || [];
    const slots = [
      { name: 'podium1Name', qty: 'podium1Qty' },
      { name: 'podium2Name', qty: 'podium2Qty' },
      { name: 'podium3Name', qty: 'podium3Qty' },
    ];

    slots.forEach((slot, i) => {
      const t = top[i];
      document.getElementById(slot.name).textContent = t ? t.name : '—';
      document.getElementById(slot.qty).textContent = t ? t.quantity : '0';
    });
  }

  function renderRecentOrders(orders, filter = 'all') {
    const tbody = document.getElementById('ordersTableBody');
    const recent = orders
      .filter(o => filter === 'all' || (o.estado || '').toLowerCase() === filter)
      .slice(0, 10);

    if (recent.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="empty-state">
        <div class="empty-state-icon">📭</div>
        Aún no hay pedidos en este filtro.
      </td></tr>`;
      return;
    }

    tbody.innerHTML = recent.map(o => {
      const items = (o.pedido_items || []).map(it => `${it.cantidad}× ${it.nombre_item}`).join(', ');
      const safeItems = escapeHtml(items);
      const fecha = o.fecha_creacion ? new Date(o.fecha_creacion).toLocaleString('es-CO', {
        day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit'
      }) : '—';
      const rawEstado = (o.estado || 'recibido').toLowerCase();
      const allowedStatuses = new Set(['recibido', 'preparando', 'enviado', 'entregado']);
      const safeEstadoClass = allowedStatuses.has(rawEstado) ? rawEstado : 'recibido';
      const safeEstadoText = escapeHtml(rawEstado);
      return `
        <tr>
          <td><span class="order-id">${escapeHtml(o.id || '')}</span></td>
          <td>${escapeHtml(o.id_comercio || '—')}</td>
          <td title="${safeItems}">${items.length > 40 ? escapeHtml(items.slice(0, 40)) + '…' : safeItems || '—'}</td>
          <td class="order-total">${fmtMoney(o.total || 0)}</td>
          <td><span class="status-pill status-pill--${safeEstadoClass}">${safeEstadoText}</span></td>
          <td style="font-family:'JetBrains Mono', monospace; font-size: 0.7rem; color: var(--text-tertiary);">${escapeHtml(fecha)}</td>
        </tr>`;
    }).join('');
  }

  // ══════════════════════════════
  // SECCIONES SECUNDARIAS (Pedidos kanban · Menú · Domiciliarios · Analytics)
  // ══════════════════════════════

  function statusKey(estado) {
    const s = (estado || '').toLowerCase();
    if (s === 'recibido' || s === 'nuevo') return 'Nuevo';
    if (s === 'preparando' || s === 'en_preparacion') return 'Preparando';
    if (s === 'enviado' || s === 'en_camino') return 'Enviado';
    if (s === 'entregado' || s === 'completado') return 'Entregado';
    return null;
  }

  const NEXT_STATUS = {
    Nuevo: { next: 'preparando', label: '👨‍🍳 Preparar' },
    Preparando: { next: 'enviado', label: '🛵 Enviar' },
    Enviado: { next: 'entregado', label: '✅ Entregado' },
  };

  function renderOrdersBoard(orders) {
    const buckets = { Nuevo: [], Preparando: [], Enviado: [], Entregado: [] };
    orders.forEach(o => {
      const k = statusKey(o.estado);
      if (k) buckets[k].push(o);
    });

    Object.keys(buckets).forEach(key => {
      const countEl = document.getElementById('count' + key);
      const cardsEl = document.getElementById('cards' + key);
      if (countEl) countEl.textContent = buckets[key].length;
      if (!cardsEl) return;

      if (buckets[key].length === 0) {
        cardsEl.innerHTML = '<div class="empty-state-mini">Sin pedidos</div>';
        return;
      }

      const actionMeta = NEXT_STATUS[key];
      cardsEl.innerHTML = buckets[key].slice(0, 10).map(o => {
        const items = (o.pedido_items || []).map(it => `${it.cantidad}× ${it.nombre_item}`).join(', ');
        const cliente = (o.datos_cliente && (o.datos_cliente.name || o.datos_cliente.nombre)) || o.id_comercio || '—';
        const fecha = o.fecha_creacion
          ? new Date(o.fecha_creacion).toLocaleString('es-CO', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
          : '';
        const orderId = String(o.id || o.order_id || '');
        return `
          <article class="board-card">
            <div class="board-card-head">
              <span class="board-card-id">${escapeHtml(orderId)}</span>
              <span class="board-card-total">${fmtMoney(o.total || 0)}</span>
            </div>
            <div class="board-card-customer">${escapeHtml(cliente)}</div>
            <div class="board-card-items">${escapeHtml(items) || 'Sin items'}</div>
            <div class="board-card-meta">${escapeHtml(fecha)}</div>
            ${actionMeta && orderId ? `<button class="board-card-action" data-order-id="${escapeHtml(orderId)}" data-next-status="${actionMeta.next}">${actionMeta.label}</button>` : ''}
          </article>`;
      }).join('');
    });

    // Badge sidebar = pedidos activos (no entregados)
    const badge = document.getElementById('ordersBadge');
    if (badge) {
      const active = buckets.Nuevo.length + buckets.Preparando.length + buckets.Enviado.length;
      badge.textContent = active;
      badge.style.display = active === 0 ? 'none' : '';
    }
  }

  async function renderMenuGrid() {
    const grid = document.getElementById('menuGrid');
    if (!grid) return;
    grid.innerHTML = '<div class="empty-state-mini">Cargando menú…</div>';
    try {
      const res = await fetch(`${API}/api/catalogo`);
      if (!res.ok) throw new Error('catalogo error');
      const data = await res.json();
      let businesses = data.businesses || [];
      catalogBusinesses = businesses;
      renderBusinessesGrid();
      if (!isAdmin && user.id_comercio) {
        businesses = businesses.filter(b => b.id === user.id_comercio);
      }
      const items = businesses.flatMap(b => (b.items || []).map(it => ({ ...it, _biz: b.name, _bizId: b.id })));
      if (items.length === 0) {
        grid.innerHTML = '<div class="empty-state-mini">Aún no hay productos en tu menú.</div>';
        return;
      }
      grid.innerHTML = items.map(it => {
        const isService = it.type === 'service' || it.type === 'servicio';
        return `
        <article class="menu-card">
          <div class="menu-card-emoji">${escapeHtml(it.emoji || '🛍️')}</div>
          <div class="menu-card-info">
            <h4>${escapeHtml(it.name)}</h4>
            <p class="menu-card-biz">${escapeHtml(it._biz)}</p>
            <p class="menu-card-price">${fmtMoney(it.price || 0)}</p>
          </div>
          <span class="menu-card-type">${isService ? 'Servicio' : 'Producto'}</span>
          ${it.id ? `<button type="button" class="menu-card-delete" data-delete-item-id="${escapeHtml(it.id)}" title="Eliminar">🗑️</button>` : ''}
        </article>`;
      }).join('');
    } catch (e) {
      grid.innerHTML = '<div class="empty-state-mini">⚠️ No se pudo cargar el menú.</div>';
    }
  }

  function renderBusinessesGrid() {
    const grid = document.getElementById('businessesGrid');
    const addBtn = document.getElementById('addBusinessBtn');
    if (addBtn) addBtn.style.display = isAdmin ? '' : 'none';
    if (!grid) return;

    let list = catalogBusinesses || [];
    if (!isAdmin && user.id_comercio) {
      list = list.filter(b => b.id === user.id_comercio);
    }
    if (list.length === 0) {
      grid.innerHTML = '<div class="empty-state-mini">No hay comercios registrados.</div>';
      return;
    }

    grid.innerHTML = list.map(b => {
      const hasGps = b.lat != null && b.lng != null;
      const gpsLabel = hasGps ? `📍 ${Number(b.lat).toFixed(4)}, ${Number(b.lng).toFixed(4)}` : 'Sin GPS';
      const itemCount = (b.items || []).length;
      return `
        <article class="business-card">
          <div class="business-card-head">
            <span class="business-card-emoji">${escapeHtml(b.emoji || '🏪')}</span>
            <div style="flex:1;min-width:0;">
              <h4>${escapeHtml(b.name)}</h4>
              <span class="business-card-cat">${escapeHtml(b.category)} · ${itemCount} ítems</span>
            </div>
            <span class="biz-gps-badge">${gpsLabel}</span>
          </div>
          <div class="business-card-meta">📌 ${escapeHtml(b.address || b.zone || 'Bucaramanga')}</div>
          <div class="business-card-meta">🕒 ${escapeHtml(b.hours || '7:00 AM - 9:00 PM')}${b.phone ? ` · 💬 ${escapeHtml(b.phone)}` : ''}</div>
          <div class="biz-actions-row">
            <button type="button" class="board-card-action biz-edit-btn" data-biz-id="${escapeHtml(b.id)}">✏️ Editar ubicación / datos</button>
            ${isAdmin ? `<button type="button" class="menu-card-delete biz-delete-btn" data-biz-id="${escapeHtml(b.id)}" data-biz-name="${escapeHtml(b.name)}" title="Eliminar comercio">🗑️</button>` : ''}
          </div>
        </article>`;
    }).join('');
  }

  function renderDriversGrid() {
    const grid = document.getElementById('driversGrid');
    if (!grid) return;
    // Demo data — en producción vendría de /api/domiciliarios
    const drivers = [
      { name: 'Carlos M.', zona: 'Cabecera del Llano', orders: 12, rating: 4.9, online: true, emoji: '🛵' },
      { name: 'Laura P.', zona: 'San Francisco', orders: 8, rating: 4.8, online: true, emoji: '🚲' },
      { name: 'Andrés R.', zona: 'La Concordia', orders: 15, rating: 4.7, online: false, emoji: '🛵' },
      { name: 'Mariana G.', zona: 'Cabecera del Llano', orders: 6, rating: 5.0, online: true, emoji: '🚶' }
    ];
    grid.innerHTML = drivers.map(d => `
      <article class="driver-card ${d.online ? 'driver-online' : 'driver-offline'}">
        <div class="driver-avatar">${d.emoji}</div>
        <div class="driver-info">
          <h4>${d.name}</h4>
          <p class="driver-zona">📍 ${d.zona}</p>
          <div class="driver-stats">
            <span>📦 ${d.orders} pedidos</span>
            <span>⭐ ${d.rating}</span>
          </div>
        </div>
        <span class="driver-status">${d.online ? '● En línea' : '○ Offline'}</span>
      </article>`).join('');
  }

  function renderAnalyticsExtras(summary) {
    // Peak chart (re-uses summary.orders_by_hour — flat array of 24 counts)
    const ctxPeak = document.getElementById('peakChart');
    if (ctxPeak && summary && Array.isArray(summary.orders_by_hour) && window.Chart) {
      if (window._peakChart) window._peakChart.destroy();
      const labels = Array.from({length: 24}, (_, i) => `${i}h`);
      const data = summary.orders_by_hour;
      const max = Math.max(...data, 1);
      const colors = data.map(v => v >= max * 0.7 ? '#00C853' : (v > 0 ? '#FFB400' : '#27272A'));
      window._peakChart = new Chart(ctxPeak, {
        type: 'bar',
        data: { labels, datasets: [{ data, backgroundColor: colors, borderRadius: 4 }] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false }, ticks: { color: '#71717A', maxTicksLimit: 12 } },
            y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { precision: 0 } }
          }
        }
      });
    }

    // Re-render revenue chart in analytics section (separate canvas)
    const ctxRev = document.getElementById('revenueChart');
    if (ctxRev && summary && Array.isArray(summary.revenue_by_day) && window.Chart) {
      if (window._revChart) window._revChart.destroy();
      const labels = summary.revenue_by_day.map(d => d.label || d.date);
      const data = summary.revenue_by_day.map(d => d.revenue);
      const grad = ctxRev.getContext('2d').createLinearGradient(0, 0, 0, 240);
      grad.addColorStop(0, 'rgba(0,200,83,0.35)');
      grad.addColorStop(1, 'rgba(0,200,83,0)');
      window._revChart = new Chart(ctxRev, {
        type: 'line',
        data: { labels, datasets: [{ data, borderColor: '#00C853', backgroundColor: grad, fill: true, tension: 0.4, pointRadius: 0, borderWidth: 2 }] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { grid: { display: false }, ticks: { color: '#71717A' } },
            y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { callback: v => '$' + (v/1000).toFixed(0) + 'k', color: '#71717A' } }
          }
        }
      });
    }
  }

  // ══════════════════════════════
  // AFFILIATIONS INBOX (Admin)
  // ══════════════════════════════
  const navAffiliations = document.getElementById('navAffiliations');
  if (navAffiliations && !isAdmin) {
    navAffiliations.style.display = 'none';
  }
  let allAffiliations = [];
  let pendingAffiliationId = null;

  async function loadAffiliations() {
    const listEl = document.getElementById('affiliationsList');
    const badgeEl = document.getElementById('affiliationsBadge');
    if (!isAdmin || !listEl) return;

    try {
      const resp = await window.barrioyaAuth.authFetch(`${API}/api/afiliaciones`);
      if (!resp.ok) return;
      const data = await resp.json();
      allAffiliations = Array.isArray(data.solicitudes) ? data.solicitudes : [];
    } catch {
      allAffiliations = [];
    }

    const pendingCount = allAffiliations.filter(a => a.estado === 'pendiente').length;
    if (badgeEl) {
      badgeEl.textContent = pendingCount;
      badgeEl.style.display = pendingCount > 0 ? '' : 'none';
    }

    if (!allAffiliations.length) {
      listEl.innerHTML = '<div class="admin-empty-box">No hay solicitudes de afiliación todavía.</div>';
      return;
    }

    listEl.innerHTML = allAffiliations.map(a => {
      const cleanPhone = String(a.telefono || '').replace(/\D/g, '');
      const waPhone = cleanPhone.length === 10 && cleanPhone.startsWith('3') ? `57${cleanPhone}` : cleanPhone;
      const waMsg = encodeURIComponent(`Hola ${a.nombre_contacto || ''}, te escribimos de BarrioYa por la solicitud de ${a.nombre_negocio || 'tu negocio'} 🚀`);
      const st = a.estado || 'pendiente';
      return `
        <div class="aff-card" data-aff-id="${escapeHtml(a.id)}">
          <div class="aff-card-top">
            <div>
              <div class="aff-card-title">${escapeHtml(a.nombre_negocio)}</div>
              <div class="aff-card-sub">${escapeHtml(a.tipo_negocio)} · 📍 ${escapeHtml(a.barrio)} · 👤 ${escapeHtml(a.nombre_contacto)} (${escapeHtml(a.telefono)})</div>
            </div>
            <span class="aff-status-pill aff-status--${escapeHtml(st)}">${escapeHtml(st)}</span>
          </div>
          ${a.mensaje ? `<div class="aff-card-msg">"${escapeHtml(a.mensaje)}"</div>` : ''}
          <div class="aff-card-actions">
            ${waPhone ? `<a href="https://wa.me/${encodeURIComponent(waPhone)}?text=${waMsg}" target="_blank" rel="noopener noreferrer" class="board-card-action aff-btn-wa">💬 WhatsApp</a>` : ''}
            <button type="button" class="board-card-action aff-create-biz-btn" data-aff-id="${escapeHtml(a.id)}">✨ Crear comercio</button>
            <button type="button" class="board-card-action aff-status-btn" data-aff-id="${escapeHtml(a.id)}" data-status="contactado">📞 Contactado</button>
            <button type="button" class="menu-card-delete aff-status-btn" data-aff-id="${escapeHtml(a.id)}" data-status="rechazado" title="Rechazar solicitud">✕</button>
          </div>
        </div>
      `;
    }).join('');
  }

  // ══════════════════════════════
  // LOAD & RENDER
  // ══════════════════════════════
  async function loadDashboard() {
    const [analytics, orders] = await Promise.all([fetchAnalytics(), fetchOrders()]);
    allOrders = orders || [];
    knownOrderIds = new Set(allOrders.map(o => o.id || o.order_id).filter(Boolean));
    initialOrdersLoaded = true;

    const summary = analytics || summaryFromOrders(allOrders);

    renderKPIs(summary);
    renderRevenueChart(summary);
    renderHourlyChart(summary);
    renderStatusDonut(summary);
    renderPodium(summary);
    renderRecentOrders(allOrders, activeTableFilter);
    renderOrdersBoard(allOrders);
    renderAnalyticsExtras(summary);
    renderMenuGrid();
    renderDriversGrid();
    loadAffiliations();
  }

  loadDashboard();

  // Kanban status transition handler
  const sectionOrders = document.getElementById('sectionOrders');
  if (sectionOrders) {
    sectionOrders.addEventListener('click', async (e) => {
      const btn = e.target.closest('.board-card-action');
      if (!btn || btn.disabled) return;
      const orderId = btn.dataset.orderId;
      const nextStatus = btn.dataset.nextStatus;
      if (!orderId || !nextStatus) return;

      btn.disabled = true;
      const origLabel = btn.textContent;
      btn.textContent = 'Actualizando...';

      try {
        const resp = await window.barrioyaAuth.authFetch(`${API}/api/pedidos/${encodeURIComponent(orderId)}`, {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ status: nextStatus }),
        });
        if (!resp.ok) {
          const err = await resp.json().catch(() => ({}));
          throw new Error(err.detail || 'Error actualizando estado');
        }
        showToast('Pedido actualizado', `${orderId} → ${nextStatus}`);
        await loadDashboard();
      } catch (err) {
        showToast('Error', err.message || 'No se pudo actualizar el pedido');
        btn.disabled = false;
        btn.textContent = origLabel;
      }
    });
  }

  // Auto-refresh every 30s (sin animación de count-up para no distraer) + alerta sonora si llega nuevo pedido
  setInterval(async () => {
    const [analytics, orders] = await Promise.all([fetchAnalytics(), fetchOrders()]);
    allOrders = orders || [];
    if (initialOrdersLoaded) {
      const newOnes = allOrders.filter(o => {
        const oid = o.id || o.order_id;
        return oid && !knownOrderIds.has(oid);
      });
      if (newOnes.length > 0) {
        const latest = newOnes[0];
        const oid = latest.id || latest.order_id;
        showToast('🔔 ¡Nuevo pedido!', `${oid} · ${fmtMoney(latest.total || 0)}`);
        playNewOrderChime();
      }
    }
    knownOrderIds = new Set(allOrders.map(o => o.id || o.order_id).filter(Boolean));
    const summary = analytics || summaryFromOrders(allOrders);

    // Update KPIs without count-up
    document.getElementById('kpiRevenue').textContent = fmtMoney(summary.total_revenue);
    document.getElementById('kpiOrders').textContent = summary.total_orders.toLocaleString('es-CO');
    document.getElementById('kpiAvgTicket').textContent = fmtMoney(summary.avg_ticket);
    document.getElementById('kpiActive').textContent = summary.active_orders.toLocaleString('es-CO');

    renderRevenueChart(summary);
    renderHourlyChart(summary);
    renderStatusDonut(summary);
    renderPodium(summary);
    renderRecentOrders(allOrders, activeTableFilter);
    renderOrdersBoard(allOrders);
  }, 30000);

  // ── Filtros de tabla ──
  document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeTableFilter = btn.dataset.filter || 'all';
      renderRecentOrders(allOrders, activeTableFilter);
    });
  });

  // ── Sidebar nav (sections) ──
  document.querySelectorAll('.sidebar-nav .nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
      const section = item.dataset.section;
      if (!section) return; // Items externos como bot-demo
      e.preventDefault();

      document.querySelectorAll('.sidebar-nav .nav-item').forEach(i => i.classList.remove('active'));
      item.classList.add('active');

      document.querySelectorAll('.content-section').forEach(s => s.classList.remove('active'));
      const target = document.getElementById('section' + section.charAt(0).toUpperCase() + section.slice(1));
      if (target) target.classList.add('active');

      const titles = {
        dashboard: 'Dashboard',
        orders: 'Pedidos',
        menu: 'Mi menú',
        businesses: 'Comercios',
        affiliations: 'Solicitudes',
        drivers: 'Domiciliarios',
        analytics: 'Analítica',
      };
      document.getElementById('pageTitle').textContent = titles[section] || section;
    });
  });

  // Sidebar toggle (mobile)
  const sidebarToggle = document.getElementById('sidebarToggle');
  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', () => {
      document.getElementById('sidebar').classList.toggle('open');
    });
  }

  // ══════════════════════════════
  // MENU CRUD MODAL (POST / DELETE)
  // ══════════════════════════════
  const productModal = document.getElementById('productModal');
  const addProductBtn = document.getElementById('addProductBtn');
  const closeProductModal = document.getElementById('closeProductModal');
  const cancelProductModal = document.getElementById('cancelProductModal');
  const productForm = document.getElementById('productForm');
  const prodComercioGroup = document.getElementById('prodComercioGroup');
  const prodComercio = document.getElementById('prodComercio');
  const saveProductBtn = document.getElementById('saveProductBtn');

  function openProductModal() {
    if (!productModal || !prodComercio) return;
    if (isAdmin) {
      if (prodComercioGroup) prodComercioGroup.style.display = '';
      prodComercio.innerHTML = catalogBusinesses.length
        ? catalogBusinesses.map(b => `<option value="${escapeHtml(b.id)}">${escapeHtml(b.name)}</option>`).join('')
        : '<option value="panaderia">Panadería Don José</option>';
    } else {
      if (prodComercioGroup) prodComercioGroup.style.display = 'none';
      prodComercio.innerHTML = `<option value="${escapeHtml(user.id_comercio || '')}" selected>${escapeHtml(user.id_comercio || '')}</option>`;
    }
    productModal.classList.add('open');
    productModal.setAttribute('aria-hidden', 'false');
  }

  function hideProductModal() {
    if (!productModal) return;
    productModal.classList.remove('open');
    productModal.setAttribute('aria-hidden', 'true');
  }

  if (addProductBtn) addProductBtn.addEventListener('click', openProductModal);
  if (closeProductModal) closeProductModal.addEventListener('click', hideProductModal);
  if (cancelProductModal) cancelProductModal.addEventListener('click', hideProductModal);
  if (productModal) {
    productModal.addEventListener('click', (e) => {
      if (e.target === productModal) hideProductModal();
    });
  }

  if (productForm) {
    productForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!saveProductBtn) return;

      const id_comercio = isAdmin ? prodComercio.value : (user.id_comercio || '');
      const payload = {
        id_comercio,
        name: document.getElementById('prodName').value.trim(),
        price: parseInt(document.getElementById('prodPrice').value, 10) || 0,
        emoji: document.getElementById('prodEmoji').value.trim() || '🛍️',
        type: document.getElementById('prodType').value,
        provider: document.getElementById('prodProvider').value.trim() || null,
        zone: document.getElementById('prodZone').value.trim() || null,
        duration: document.getElementById('prodDuration').value.trim() || null,
      };

      saveProductBtn.disabled = true;
      const origText = saveProductBtn.textContent;
      saveProductBtn.textContent = 'Guardando...';

      try {
        const res = await window.barrioyaAuth.authFetch(`${API}/api/catalogo/items`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'No se pudo guardar el producto');
        }
        productForm.reset();
        document.getElementById('prodEmoji').value = '🛍️';
        hideProductModal();
        showToast('Catálogo actualizado', `Se agregó "${payload.name}"`);
        await renderMenuGrid();
      } catch (err) {
        showToast('Error', err.message || 'No se pudo agregar al menú');
      } finally {
        saveProductBtn.disabled = false;
        saveProductBtn.textContent = origText;
      }
    });
  }

  const menuGrid = document.getElementById('menuGrid');
  if (menuGrid) {
    menuGrid.addEventListener('click', async (e) => {
      const btn = e.target.closest('.menu-card-delete');
      if (!btn || btn.disabled) return;
      const itemId = btn.dataset.deleteItemId;
      if (!itemId) return;
      if (!confirm('¿Eliminar este ítem del menú?')) return;

      btn.disabled = true;
      try {
        const res = await window.barrioyaAuth.authFetch(`${API}/api/catalogo/items/${encodeURIComponent(itemId)}`, {
          method: 'DELETE',
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || 'No se pudo eliminar');
        }
        showToast('Ítem eliminado', 'Se actualizó el catálogo');
        await renderMenuGrid();
      } catch (err) {
        showToast('Error', err.message || 'No se pudo eliminar');
        btn.disabled = false;
      }
    });
  }

  // ══════════════════════════════
  // BUSINESSES CRUD + LEAFLET PICKER
  // ══════════════════════════════
  const businessModal = document.getElementById('businessModal');
  const addBusinessBtn = document.getElementById('addBusinessBtn');
  const closeBusinessModal = document.getElementById('closeBusinessModal');
  const cancelBusinessModal = document.getElementById('cancelBusinessModal');
  const businessForm = document.getElementById('businessForm');
  const bizModalTitle = document.getElementById('businessModalTitle');
  const bizIdInput = document.getElementById('bizId');
  const bizLatInput = document.getElementById('bizLat');
  const bizLngInput = document.getElementById('bizLng');
  const bizGeocodeBtn = document.getElementById('bizGeocodeBtn');
  const bizOwnerFields = document.getElementById('bizOwnerAccountFields');
  const saveBusinessBtn = document.getElementById('saveBusinessBtn');

  let editingBusinessId = null;
  let bizMap = null;
  let bizMarker = null;

  function setMapCoords(lat, lng) {
    const safeLat = Number(lat) || 7.1180;
    const safeLng = Number(lng) || -73.1140;
    if (bizLatInput) bizLatInput.value = safeLat.toFixed(6);
    if (bizLngInput) bizLngInput.value = safeLng.toFixed(6);
    if (bizMap && bizMarker) {
      bizMarker.setLatLng([safeLat, safeLng]);
      bizMap.setView([safeLat, safeLng], 15);
    }
  }

  function ensureBizMap(lat, lng) {
    if (typeof L === 'undefined') return;
    const container = document.getElementById('bizMapPicker');
    if (!container) return;
    if (!bizMap) {
      bizMap = L.map('bizMapPicker').setView([lat, lng], 15);
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap',
        maxZoom: 19,
      }).addTo(bizMap);
      bizMarker = L.marker([lat, lng], { draggable: true }).addTo(bizMap);
      bizMarker.on('dragend', () => {
        const pos = bizMarker.getLatLng();
        setMapCoords(pos.lat, pos.lng);
      });
      bizMap.on('click', (e) => setMapCoords(e.latlng.lat, e.latlng.lng));
    }
    setTimeout(() => {
      bizMap.invalidateSize();
      setMapCoords(lat, lng);
    }, 180);
  }

  function openBusinessModal(biz = null, options = {}) {
    if (!businessModal) return;
    const isEdit = Boolean(biz && !options.prefillMode);
    editingBusinessId = isEdit ? biz.id : null;
    if (bizModalTitle) bizModalTitle.textContent = isEdit ? `Editar ${biz.name}` : 'Nuevo comercio afiliado';

    if (isEdit) {
      bizIdInput.value = biz.id;
      bizIdInput.disabled = true;
      document.getElementById('bizName').value = biz.name || '';
      document.getElementById('bizEmoji').value = biz.emoji || '🏪';
      document.getElementById('bizCategory').value = biz.category || 'domicilios';
      document.getElementById('bizZone').value = biz.zone || '';
      document.getElementById('bizAddress').value = biz.address || '';
      document.getElementById('bizHours').value = biz.hours || '7:00 AM - 9:00 PM';
      document.getElementById('bizPhone').value = biz.phone || '';
      if (bizOwnerFields) bizOwnerFields.style.display = 'none';
    } else {
      businessForm.reset();
      bizIdInput.disabled = false;
      document.getElementById('bizId').value = (biz && biz.id) || '';
      document.getElementById('bizName').value = (biz && biz.name) || '';
      document.getElementById('bizEmoji').value = (biz && biz.emoji) || '🏪';
      document.getElementById('bizCategory').value = (biz && biz.category) || 'domicilios';
      document.getElementById('bizZone').value = (biz && biz.zone) || '';
      document.getElementById('bizAddress').value = (biz && biz.address) || '';
      document.getElementById('bizHours').value = (biz && biz.hours) || '7:00 AM - 9:00 PM';
      document.getElementById('bizPhone').value = (biz && biz.phone) || '';
      if (bizOwnerFields) bizOwnerFields.style.display = isAdmin ? '' : 'none';
    }

    const lat = biz && biz.lat != null ? biz.lat : 7.1180;
    const lng = biz && biz.lng != null ? biz.lng : -73.1140;
    businessModal.classList.add('open');
    businessModal.setAttribute('aria-hidden', 'false');
    ensureBizMap(lat, lng);
  }

  function hideBusinessModal() {
    if (!businessModal) return;
    businessModal.classList.remove('open');
    businessModal.setAttribute('aria-hidden', 'true');
  }

  if (addBusinessBtn) addBusinessBtn.addEventListener('click', () => openBusinessModal(null));
  if (closeBusinessModal) closeBusinessModal.addEventListener('click', hideBusinessModal);
  if (cancelBusinessModal) cancelBusinessModal.addEventListener('click', hideBusinessModal);
  if (businessModal) {
    businessModal.addEventListener('click', (e) => {
      if (e.target === businessModal) hideBusinessModal();
    });
  }

  if (bizGeocodeBtn) {
    bizGeocodeBtn.addEventListener('click', async () => {
      const addr = (document.getElementById('bizAddress').value || document.getElementById('bizZone').value || '').trim();
      if (!addr) return;
      bizGeocodeBtn.disabled = true;
      bizGeocodeBtn.textContent = 'Buscando...';
      try {
        const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(addr + ', Bucaramanga, Colombia')}&format=json&limit=1`;
        const r = await fetch(url, { headers: { Accept: 'application/json' } });
        const data = await r.json();
        if (data && data.length > 0) {
          setMapCoords(parseFloat(data[0].lat), parseFloat(data[0].lon));
          showToast('Ubicación encontrada', addr);
        } else {
          showToast('Sin coincidencia exacta', 'Arrastra el pin manualmente en el mapa');
        }
      } catch {
        showToast('Error de red', 'Arrastra el pin manualmente en el mapa');
      } finally {
        bizGeocodeBtn.disabled = false;
        bizGeocodeBtn.textContent = '📍 Ubicar';
      }
    });
  }

  if (businessForm) {
    businessForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (!saveBusinessBtn) return;

      const basePayload = {
        name: document.getElementById('bizName').value.trim(),
        emoji: document.getElementById('bizEmoji').value.trim() || '🏪',
        category: document.getElementById('bizCategory').value,
        zone: document.getElementById('bizZone').value.trim(),
        address: document.getElementById('bizAddress').value.trim(),
        hours: document.getElementById('bizHours').value.trim() || '7:00 AM - 9:00 PM',
        phone: document.getElementById('bizPhone').value.trim() || null,
        lat: parseFloat(bizLatInput.value),
        lng: parseFloat(bizLngInput.value),
      };

      saveBusinessBtn.disabled = true;
      const origText = saveBusinessBtn.textContent;
      saveBusinessBtn.textContent = 'Guardando...';

      try {
        let resp;
        if (editingBusinessId) {
          resp = await window.barrioyaAuth.authFetch(`${API}/api/comercios/${encodeURIComponent(editingBusinessId)}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(basePayload),
          });
        } else {
          const createPayload = { id: bizIdInput.value.trim().toLowerCase(), ...basePayload };
          const ownerEmail = document.getElementById('bizOwnerEmail').value.trim();
          const ownerPass = document.getElementById('bizOwnerPassword').value;
          const ownerName = document.getElementById('bizOwnerName').value.trim();
          if (ownerEmail && ownerPass) {
            createPayload.owner_email = ownerEmail;
            createPayload.owner_password = ownerPass;
            if (ownerName) createPayload.owner_name = ownerName;
          }
          resp = await window.barrioyaAuth.authFetch(`${API}/api/comercios`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(createPayload),
          });
        }

        if (!resp.ok) {
          const err = await resp.json().catch(() => ({}));
          throw new Error(err.detail || 'No se pudo guardar el comercio');
        }

        if (pendingAffiliationId && !editingBusinessId) {
          try {
            await window.barrioyaAuth.authFetch(`${API}/api/afiliaciones/${encodeURIComponent(pendingAffiliationId)}`, {
              method: 'PATCH',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ status: 'aprobado' }),
            });
            pendingAffiliationId = null;
            loadAffiliations();
          } catch {}
        }

        hideBusinessModal();
        showToast('Comercio guardado', basePayload.name);
        await renderMenuGrid();
      } catch (err) {
        showToast('Error', err.message || 'No se pudo guardar el comercio');
      } finally {
        saveBusinessBtn.disabled = false;
        saveBusinessBtn.textContent = origText;
      }
    });
  }

  const affiliationsListEl = document.getElementById('affiliationsList');
  if (affiliationsListEl) {
    affiliationsListEl.addEventListener('click', async (e) => {
      const createBtn = e.target.closest('.aff-create-biz-btn');
      if (createBtn) {
        const aff = allAffiliations.find(a => a.id === createBtn.dataset.affId);
        if (!aff) return;
        pendingAffiliationId = aff.id;
        const slug = String(aff.nombre_negocio || 'comercio')
          .toLowerCase()
          .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
          .replace(/[^a-z0-9]+/g, '')
          .slice(0, 28) || 'comercio';
        const rawDigits = String(aff.telefono || '').replace(/\D/g, '');
        const normPhone = rawDigits.length === 10 && rawDigits.startsWith('3') ? `57${rawDigits}` : rawDigits;
        const catMap = { paseador: 'mascotas', mandadero: 'mandados', tecnico: 'tecnicos', tutor: 'tecnicos' };
        openBusinessModal(
          {
            id: slug,
            name: aff.nombre_negocio || '',
            category: catMap[aff.tipo_negocio] || 'domicilios',
            zone: aff.barrio || 'Bucaramanga',
            phone: normPhone,
          },
          { prefillMode: true }
        );
        return;
      }

      const statusBtn = e.target.closest('.aff-status-btn');
      if (statusBtn && !statusBtn.disabled) {
        const affId = statusBtn.dataset.affId;
        const nextStatus = statusBtn.dataset.status;
        statusBtn.disabled = true;
        try {
          const resp = await window.barrioyaAuth.authFetch(`${API}/api/afiliaciones/${encodeURIComponent(affId)}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: nextStatus }),
          });
          if (!resp.ok) throw new Error('Error actualizando solicitud');
          showToast('Solicitud actualizada', `${affId} → ${nextStatus}`);
          await loadAffiliations();
        } catch (err) {
          showToast('Error', err.message || 'No se pudo actualizar');
          statusBtn.disabled = false;
        }
      }
    });
  }

  const businessesGrid = document.getElementById('businessesGrid');
  if (businessesGrid) {
    businessesGrid.addEventListener('click', async (e) => {
      const editBtn = e.target.closest('.biz-edit-btn');
      if (editBtn) {
        const biz = catalogBusinesses.find(b => b.id === editBtn.dataset.bizId);
        if (biz) openBusinessModal(biz);
        return;
      }
      const delBtn = e.target.closest('.biz-delete-btn');
      if (delBtn && !delBtn.disabled) {
        const id = delBtn.dataset.bizId;
        const name = delBtn.dataset.bizName || id;
        if (!confirm(`¿Eliminar el comercio "${name}" y sus datos asociados?`)) return;
        delBtn.disabled = true;
        try {
          const res = await window.barrioyaAuth.authFetch(`${API}/api/comercios/${encodeURIComponent(id)}`, {
            method: 'DELETE',
          });
          if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.detail || 'No se pudo eliminar');
          }
          showToast('Comercio eliminado', name);
          await renderMenuGrid();
        } catch (err) {
          showToast('Error', err.message || 'No se pudo eliminar');
          delBtn.disabled = false;
        }
      }
    });
  }
});
