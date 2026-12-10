/* ==========================================================
   BarrioYa — Tracking JavaScript (Live Order Status + Map)
   Consulta el estado real en GET /api/pedidos/{order_id}/estado
   y posiciona la ruta en Leaflet según el avance del pedido.
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const API_BASE = (window.API_BASE_URL || '').replace(/\/$/, '');
  const WA_PHONE = window.BARYO_PHONE || '573046279171';

  const statusTimeline = document.getElementById('statusTimeline');
  const etaValueEl = document.getElementById('etaValue');
  const trackingTitleEl = document.getElementById('trackingTitle');
  const trackingOrderIdEl = document.getElementById('trackingOrderId');
  const supportTitleEl = document.getElementById('supportTitle');
  const supportSubtitleEl = document.getElementById('supportSubtitle');
  const supportWaBtn = document.getElementById('supportWaBtn');
  const whatsappFloat = document.getElementById('whatsappFloat');
  const lookupForm = document.getElementById('orderLookupForm');
  const lookupInput = document.getElementById('orderLookupInput');
  const lookupError = document.getElementById('orderLookupError');

  let activeOrderId = null;
  let lastKnownEstado = 'recibido';
  let pollTimer = null;
  let mapController = null;

  function fmtPrice(p) {
    return '$' + (p || 0).toLocaleString('es-CO');
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function isServiceItem(it) {
    const val = String((it && it.type) || '').trim().toLowerCase();
    return val === 'service' || val === 'servicio';
  }

  function getOrderIdFromUrl() {
    try {
      const params = new URLSearchParams(window.location.search);
      const q = (params.get('order') || '').trim().toUpperCase();
      return /^BY-\d{8}$/.test(q) ? q : null;
    } catch {
      return null;
    }
  }

  function getLocalOrder() {
    try {
      const lastOrder = JSON.parse(localStorage.getItem('barrioya_last_order') || 'null');
      if (lastOrder && Array.isArray(lastOrder.items) && lastOrder.items.length) {
        return lastOrder;
      }
    } catch (_) { /* ignore */ }
    return null;
  }

  function renderOrderSummary(liveOrder = null) {
    const wrap = document.getElementById('orderSummaryItems');
    if (!wrap) return;

    let order = null;
    if (liveOrder) {
      order = {
        id: liveOrder.order_id,
        shop: liveOrder.business || liveOrder.id_comercio || '',
        items: (liveOrder.items || []).map(it => ({
          name: it.name,
          quantity: it.quantity ?? 1,
          subtotal: it.subtotal,
          price: it.price,
        })),
        delivery: liveOrder.delivery_fee ?? 0,
        total: liveOrder.total ?? 0,
      };
    } else {
      order = getLocalOrder();
      if (!order) {
        try {
          const rawCart = sessionStorage.getItem('barrioya_cart') || localStorage.getItem('barrioya_cart') || 'null';
          const cart = JSON.parse(rawCart);
          if (cart && Array.isArray(cart.items) && cart.items.length) {
            const items = cart.items.map(it => ({
              name: it.name,
              quantity: it.qty ?? it.quantity ?? 1,
              price: it.price,
              type: it.type,
            }));
            const subtotal = items.reduce((s, it) => s + (it.price * it.quantity), 0);
            const hasProducts = items.some(it => !isServiceItem(it));
            const delivery = hasProducts ? (window.DELIVERY_FEE || 2500) : 0;
            order = {
              items,
              subtotal,
              delivery,
              total: subtotal + delivery,
              shop: cart.businessName || cart.shop || '',
            };
          }
        } catch (e) {
          console.warn('[tracking] No se pudo leer carrito:', e);
        }
      }
    }

    if (!order || !order.items || !order.items.length) {
      wrap.innerHTML = `
        <div class="empty-order-msg">
          <p>📭 Aún no tienes un pedido reciente.</p>
          <a href="servicios.html" class="btn btn-primary" style="margin-top: 1rem;">Hacer un pedido</a>
        </div>`;
      return;
    }

    const itemsHTML = order.items.map(it => {
      const qty = it.quantity ?? it.qty ?? 1;
      const rowTotal = it.subtotal != null ? it.subtotal : ((it.price || 0) * qty);
      return `
      <div class="order-item">
        <div>${escapeHtml(it.name)} <span class="qty">x${qty}</span></div>
        <div>${fmtPrice(rowTotal)}</div>
      </div>`;
    }).join('');

    const deliveryFee = order.delivery ?? 0;

    wrap.innerHTML = `
      ${order.shop ? `<div class="order-shop">🏪 ${escapeHtml(order.shop)}</div>` : ''}
      ${itemsHTML}
      <div class="order-item" style="color: var(--color-text-light);">
        <div>Envío</div>
        <div>${deliveryFee > 0 ? fmtPrice(deliveryFee) : 'Sin costo'}</div>
      </div>
      <div class="order-total">
        <div>Total</div>
        <div>${fmtPrice(order.total)}</div>
      </div>`;
  }

  // Botón "Nuevo pedido" → limpia cart + last_order y va a servicios
  const clearBtn = document.getElementById('clearOrderBtn');
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      if (!confirm('¿Iniciar un pedido nuevo? Se borrará el pedido actual.')) return;
      try {
        sessionStorage.removeItem('barrioya_cart');
        localStorage.removeItem('barrioya_cart');
        localStorage.removeItem('barrioya_last_order');
      } catch (e) {}
      window.location.href = 'servicios.html';
    });
  }

  // ── Status UI Mapping ──
  const STATUS_META = {
    recibido: {
      stepIdx: 0,
      title: 'Pedido recibido ✅',
      etaHtml: 'Recibido <span>· ~25 min</span>',
      supportTitle: 'Comercio notificado',
      supportSub: 'Estamos confirmando tu pedido con el negocio.',
    },
    preparando: {
      stepIdx: 1,
      title: 'Preparando tu pedido 👨‍🍳',
      etaHtml: '~18 <span>min</span>',
      supportTitle: 'En preparación',
      supportSub: 'Tu pedido está siendo alistado en el comercio.',
    },
    enviado: {
      stepIdx: 2,
      title: 'Tu pedido está en camino 🛵',
      etaHtml: '~10 <span>min</span>',
      supportTitle: 'Domiciliario en ruta',
      supportSub: 'El repartidor va hacia tu dirección de entrega.',
    },
    entregado: {
      stepIdx: 3,
      title: '¡Tu pedido ha llegado! 🎉',
      etaHtml: '¡Entregado! 🎉',
      supportTitle: 'Pedido entregado',
      supportSub: '¡Gracias por apoyar los comercios de tu barrio!',
    },
  };

  function applyOrderStatusUI(estado, orderId, businessName) {
    const norm = STATUS_META[estado] ? estado : 'recibido';
    lastKnownEstado = norm;
    const meta = STATUS_META[norm];

    if (trackingOrderIdEl) {
      trackingOrderIdEl.textContent = orderId ? `Pedido #${orderId}` : 'Sin pedido activo';
    }
    if (trackingTitleEl) {
      trackingTitleEl.textContent = meta.title;
    }
    if (etaValueEl) {
      etaValueEl.innerHTML = meta.etaHtml;
      etaValueEl.style.fontSize = norm === 'entregado' ? '1.45rem' : '';
    }
    if (supportTitleEl) {
      supportTitleEl.textContent = businessName ? `${businessName} · ${meta.supportTitle}` : meta.supportTitle;
    }
    if (supportSubtitleEl) {
      supportSubtitleEl.textContent = meta.supportSub;
    }

    const waMsg = encodeURIComponent(
      orderId
        ? `Hola BarrioYa! 👋 Quiero consultar el estado de mi pedido #${orderId}`
        : 'Hola BarrioYa! 👋 Quiero consultar sobre un pedido'
    );
    const waHref = `https://wa.me/${WA_PHONE}?text=${waMsg}`;
    if (supportWaBtn) supportWaBtn.setAttribute('href', waHref);
    if (whatsappFloat) whatsappFloat.setAttribute('href', waHref);

    if (statusTimeline) {
      const steps = statusTimeline.querySelectorAll('.status-step');
      const idx = meta.stepIdx;
      steps.forEach((s, i) => {
        s.classList.remove('completed', 'active', 'pending');
        const dot = s.querySelector('.status-dot');
        if (i < idx || norm === 'entregado') {
          s.classList.add('completed');
          if (dot) dot.textContent = '✓';
        } else if (i === idx) {
          s.classList.add('active');
          if (dot) dot.textContent = i === 2 ? '🛵' : String(i + 1);
        } else {
          s.classList.add('pending');
          if (dot) dot.textContent = String(i + 1);
        }
      });

      const deliveredP = document.getElementById('deliveredTime');
      if (deliveredP) {
        deliveredP.textContent = norm === 'entregado'
          ? 'Entregado con éxito'
          : 'Pendiente de entrega';
      }
    }

    const etaCard = document.querySelector('.eta-card');
    if (etaCard && norm === 'entregado') {
      etaCard.style.background = 'linear-gradient(135deg, #C8E6C9, #A5D6A7)';
    } else if (etaCard) {
      etaCard.style.background = '';
    }

    if (mapController) {
      mapController.setStatus(norm);
    }
  }

  // ══════════════════════════════════════════════════════════
  //  DYNAMIC MAP (Bucaramanga + OSRM Route synced to real status)
  // ══════════════════════════════════════════════════════════
  const STORES = [
    { lat: 7.1180, lng: -73.1140, name: 'Panadería Don José' },
    { lat: 7.1254, lng: -73.1198, name: 'Restaurante La Sazón' },
    { lat: 7.1300, lng: -73.1150, name: 'Tienda Doña Carmen' },
    { lat: 7.1200, lng: -73.1250, name: 'Mascotas' },
    { lat: 7.1130, lng: -73.1080, name: 'Mandados' },
  ];

  async function geocodeAddress(address) {
    try {
      const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(
        address + ', Bucaramanga, Colombia'
      )}&format=json&limit=1&bounded=1&viewbox=-73.17,7.18,-73.05,7.06`;

      const response = await fetch(url, { headers: { Accept: 'application/json' } });
      const results = await response.json();
      if (results && results.length > 0) {
        return { lat: parseFloat(results[0].lat), lng: parseFloat(results[0].lon) };
      }
      return null;
    } catch (err) {
      console.warn('[tracking] Geocoding failed:', err);
      return null;
    }
  }

  async function generateRoute(start, end, numPoints = 40) {
    try {
      const url = `https://router.project-osrm.org/route/v1/driving/${start.lng},${start.lat};${end.lng},${end.lat}?overview=full&geometries=geojson`;
      const response = await fetch(url);
      const data = await response.json();
      if (data.code === 'Ok' && data.routes && data.routes.length > 0) {
        const coords = data.routes[0].geometry.coordinates;
        const raw = coords.map(c => ({ lat: c[1], lng: c[0] }));
        if (raw.length <= numPoints * 2) return raw;
        const step = (raw.length - 1) / (numPoints - 1);
        const sampled = [];
        for (let i = 0; i < numPoints; i++) sampled.push(raw[Math.round(i * step)]);
        return sampled;
      }
    } catch (err) {
      console.warn('[tracking] OSRM failed, using Bézier fallback:', err);
    }

    const points = [];
    const dx = end.lng - start.lng;
    const dy = end.lat - start.lat;
    const perpX = -dy * 0.25;
    const perpY = dx * 0.25;
    const cp1 = { lat: start.lat + dy * 0.33 + perpY, lng: start.lng + dx * 0.33 + perpX };
    const cp2 = { lat: start.lat + dy * 0.66 - perpY * 0.5, lng: start.lng + dx * 0.66 - perpX * 0.5 };
    for (let i = 0; i <= numPoints; i++) {
      const t = i / numPoints;
      const u = 1 - t;
      points.push({
        lat: u * u * u * start.lat + 3 * u * u * t * cp1.lat + 3 * u * t * t * cp2.lat + t * t * t * end.lat,
        lng: u * u * u * start.lng + 3 * u * u * t * cp1.lng + 3 * u * t * t * cp2.lng + t * t * t * end.lng,
      });
    }
    return points;
  }

  const MOTO_SVG = `
    <svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="18.5" cy="17.5" r="3.5"/>
      <circle cx="5.5" cy="17.5" r="3.5"/>
      <path d="M15 6a1 1 0 1 0 0-2 1 1 0 0 0 0 2zm-3 11.5V14l-3-3 4-3 2 3h2"/>
      <path d="M5.5 17.5h0"/>
    </svg>`;

  function createDivIcon(className, content) {
    return L.divIcon({
      className: '',
      html: `<div class="${className}">${content}</div>`,
      iconSize: [40, 40],
      iconAnchor: [20, 20],
      popupAnchor: [0, -25],
    });
  }

  async function initMap(shopName = '', address = '') {
    const mapEl = document.getElementById('map');
    if (!mapEl || typeof L === 'undefined') return null;

    let destination = address ? await geocodeAddress(address) : null;
    if (!destination) {
      destination = { lat: 7.1195, lng: -73.1125 };
    }

    let origin = null;
    let storeName = shopName || 'Comercio BarrioYa';
    if (shopName) {
      const match = STORES.find(s =>
        s.name.toLowerCase().includes(shopName.toLowerCase()) ||
        shopName.toLowerCase().includes(s.name.toLowerCase())
      );
      if (match) {
        origin = { lat: match.lat, lng: match.lng };
        storeName = match.name;
      }
    }
    if (!origin) {
      origin = { lat: STORES[0].lat, lng: STORES[0].lng };
    }

    const ROUTE_POINTS = await generateRoute(origin, destination, 40);
    const midLat = (origin.lat + destination.lat) / 2;
    const midLng = (origin.lng + destination.lng) / 2;

    const map = L.map('map', { zoomControl: true, attributionControl: true }).setView([midLat, midLng], 15);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    }).addTo(map);

    L.marker([origin.lat, origin.lng], {
      icon: createDivIcon('marker-origin', '🏪'),
    }).addTo(map).bindPopup(`<strong>${escapeHtml(storeName)}</strong><br>Punto de recogida`);

    L.marker([destination.lat, destination.lng], {
      icon: createDivIcon('marker-destination', '📍'),
    }).addTo(map).bindPopup('<strong>Tu ubicación</strong><br>Punto de entrega');

    const driverMarker = L.marker([ROUTE_POINTS[0].lat, ROUTE_POINTS[0].lng], {
      icon: createDivIcon('marker-driver', MOTO_SVG),
      zIndexOffset: 1000,
    }).addTo(map).bindPopup('<strong>Domiciliario BarrioYa</strong>');

    const routeLatLngs = ROUTE_POINTS.map(p => [p.lat, p.lng]);
    L.polyline(routeLatLngs, {
      color: '#00C853',
      weight: 5,
      opacity: 0.35,
      dashArray: '10, 8',
      lineCap: 'round',
    }).addTo(map);

    const traveledLine = L.polyline([], {
      color: '#00C853',
      weight: 6,
      opacity: 1,
      lineCap: 'round',
    }).addTo(map);

    map.fitBounds(L.latLngBounds(routeLatLngs).pad(0.15));
    setTimeout(() => map.invalidateSize(), 400);
    window.addEventListener('resize', () => setTimeout(() => map.invalidateSize(), 100));

    return {
      setStatus(estado) {
        const lastIdx = ROUTE_POINTS.length - 1;
        let idx = 0;
        if (estado === 'preparando') idx = Math.max(1, Math.floor(lastIdx * 0.1));
        else if (estado === 'enviado') idx = Math.floor(lastIdx * 0.6);
        else if (estado === 'entregado') idx = lastIdx;

        const pt = ROUTE_POINTS[idx];
        driverMarker.setLatLng([pt.lat, pt.lng]);
        traveledLine.setLatLngs(ROUTE_POINTS.slice(0, idx + 1).map(p => [p.lat, p.lng]));
      },
    };
  }

  // ══════════════════════════════════════════════════════════
  //  LIVE POLLING CONTROLLER
  // ══════════════════════════════════════════════════════════
  async function fetchLiveOrderStatus(orderId) {
    if (!orderId) return false;
    if (lookupError) lookupError.textContent = '';

    try {
      const resp = await fetch(`${API_BASE}/api/pedidos/${encodeURIComponent(orderId)}/estado`);
      if (!resp.ok) {
        if (resp.status === 404 && lookupError) {
          lookupError.textContent = `No encontramos el pedido ${orderId}.`;
        }
        return false;
      }
      const data = await resp.json();
      renderOrderSummary(data);
      applyOrderStatusUI(data.estado, data.order_id, data.business);

      if (data.estado === 'entregado' && pollTimer) {
        clearInterval(pollTimer);
        pollTimer = null;
      }
      return true;
    } catch (err) {
      console.warn('[tracking] Error consultando estado:', err);
      return false;
    }
  }

  function startTracking(orderId) {
    if (pollTimer) clearInterval(pollTimer);
    activeOrderId = orderId;
    if (!orderId) return;

    if (lookupInput) lookupInput.value = orderId;
    fetchLiveOrderStatus(orderId);
    pollTimer = setInterval(() => fetchLiveOrderStatus(orderId), 15000);
  }

  if (lookupForm) {
    lookupForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const raw = (lookupInput ? lookupInput.value : '').trim().toUpperCase();
      const normalized = raw.startsWith('#') ? raw.slice(1) : raw;
      if (!/^BY-\d{8}$/.test(normalized)) {
        if (lookupError) lookupError.textContent = 'Ingresa un código válido (ej: BY-12345678).';
        return;
      }
      startTracking(normalized);
    });
  }

  (async () => {
    const localOrder = getLocalOrder();
    const initialId = getOrderIdFromUrl() || (localOrder && localOrder.id) || null;
    renderOrderSummary();

    if (initialId) {
      applyOrderStatusUI('recibido', initialId, localOrder?.shop || '');
      startTracking(initialId);
    } else {
      applyOrderStatusUI('recibido', null, '');
    }

    // Inicializar mapa en paralelo sin bloquear el estado real del pedido
    mapController = await initMap(localOrder?.shop || '', localOrder?.address || '');
    if (mapController) {
      mapController.setStatus(lastKnownEstado);
    }
  })();
});
