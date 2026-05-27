/* ==========================================================
   BarrioYa — Tracking JavaScript (v3 — Dynamic Routes)
   Leaflet.js map with smooth real-time driver tracking.
   Coordinates are now resolved dynamically via geocoding
   instead of being hardcoded.
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {

  // ── Order Summary: render último pedido o estado vacío ──
  function fmtPrice(p) { return '$' + (p || 0).toLocaleString('es-CO'); }
  function renderOrderSummary() {
    const wrap = document.getElementById('orderSummaryItems');
    if (!wrap) return;

    // Prioridad: barrioya_last_order (pedido confirmado) > barrioya_cart (sesión activa)
    let order = null;
    try {
      const lastOrder = JSON.parse(localStorage.getItem('barrioya_last_order') || 'null');
      if (lastOrder && Array.isArray(lastOrder.items) && lastOrder.items.length) {
        order = lastOrder;
      } else {
        const cart = JSON.parse(localStorage.getItem('barrioya_cart') || 'null');
        if (cart && Array.isArray(cart.items) && cart.items.length) {
          const subtotal = cart.items.reduce((s, it) => s + (it.price * it.quantity), 0);
          order = {
            items: cart.items.map(it => ({ name: it.name, quantity: it.quantity, price: it.price })),
            subtotal,
            delivery: 2500,
            total: subtotal + 2500,
            shop: cart.shop || ''
          };
        }
      }
    } catch (e) {
      console.warn('[tracking] No se pudo leer pedido:', e);
    }

    if (!order || !order.items.length) {
      wrap.innerHTML = `
        <div class="empty-order-msg">
          <p>📭 Aún no tienes un pedido reciente.</p>
          <a href="servicios.html" class="btn btn-primary" style="margin-top: 1rem;">Hacer un pedido</a>
        </div>`;
      return;
    }

    const itemsHTML = order.items.map(it => `
      <div class="order-item">
        <div>${it.name} <span class="qty">x${it.quantity}</span></div>
        <div>${fmtPrice(it.price * it.quantity)}</div>
      </div>`).join('');

    wrap.innerHTML = `
      ${order.shop ? `<div class="order-shop">🏪 ${order.shop}</div>` : ''}
      ${itemsHTML}
      <div class="order-item" style="color: var(--color-text-light);">
        <div>Envío</div>
        <div>${fmtPrice(order.delivery || 2500)}</div>
      </div>
      <div class="order-total">
        <div>Total</div>
        <div>${fmtPrice(order.total)}</div>
      </div>`;
  }

  renderOrderSummary();

  // Botón "Nuevo pedido" → limpia cart + last_order y va a servicios
  const clearBtn = document.getElementById('clearOrderBtn');
  if (clearBtn) {
    clearBtn.addEventListener('click', () => {
      if (!confirm('¿Iniciar un pedido nuevo? Se borrará el pedido actual.')) return;
      try {
        localStorage.removeItem('barrioya_cart');
        localStorage.removeItem('barrioya_last_order');
      } catch (e) {}
      window.location.href = 'servicios.html';
    });
  }

  // ══════════════════════════════════════════════════════════
  //  DYNAMIC TRACKING SYSTEM
  //  Geocodes the delivery address, picks a store origin,
  //  generates an interpolated route, and animates the driver.
  // ══════════════════════════════════════════════════════════

  // ── Known Bucaramanga Stores (origin candidates) ──
  const STORES = [
    { lat: 7.1180, lng: -73.1140, name: 'Panadería Don José' },
    { lat: 7.1254, lng: -73.1198, name: 'Tienda El Centro' },
    { lat: 7.1300, lng: -73.1150, name: 'Mini Mercado San Francisco' },
    { lat: 7.1200, lng: -73.1250, name: 'Supermercado La 36' },
    { lat: 7.1130, lng: -73.1080, name: 'Farmacia Sotomayor' },
  ];

  // ── Geocode an address using the Nominatim API ──
  async function geocodeAddress(address) {
    try {
      const url = `https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(
        address + ', Bucaramanga, Colombia'
      )}&format=json&limit=1&bounded=1&viewbox=-73.17,7.18,-73.05,7.06`;

      const response = await fetch(url, {
        headers: { 'Accept': 'application/json' }
      });
      const results = await response.json();

      if (results && results.length > 0) {
        return {
          lat: parseFloat(results[0].lat),
          lng: parseFloat(results[0].lon)
        };
      }
      return null;
    } catch (err) {
      console.warn('[tracking] Geocoding failed:', err);
      return null;
    }
  }

  // ── Generate route between two points using OSRM (free, no API key) ──
  // Falls back to smooth Bézier interpolation if OSRM is unavailable.
  async function generateRoute(start, end, numPoints = 40) {
    try {
      // OSRM expects lng,lat order
      const url = `https://router.project-osrm.org/route/v1/driving/${start.lng},${start.lat};${end.lng},${end.lat}?overview=full&geometries=geojson`;
      const response = await fetch(url);
      const data = await response.json();

      if (data.code === 'Ok' && data.routes && data.routes.length > 0) {
        const coords = data.routes[0].geometry.coordinates; // [lng, lat] pairs
        // Convert to {lat, lng} and subsample if too many points
        const raw = coords.map(c => ({ lat: c[1], lng: c[0] }));
        if (raw.length <= numPoints * 2) return raw;
        // Subsample evenly
        const step = (raw.length - 1) / (numPoints - 1);
        const sampled = [];
        for (let i = 0; i < numPoints; i++) {
          sampled.push(raw[Math.round(i * step)]);
        }
        return sampled;
      }
    } catch (err) {
      console.warn('[tracking] OSRM failed, using Bézier fallback:', err);
    }

    // ── Smooth Bézier fallback (no random jitter) ──
    // Creates a gentle curved path using two control points offset
    // perpendicular to the direct line, simulating natural street turns.
    const points = [];
    const dx = end.lng - start.lng;
    const dy = end.lat - start.lat;
    // Perpendicular offset for the control points (gentle curve)
    const perpX = -dy * 0.25;
    const perpY =  dx * 0.25;
    // Two control points for a cubic Bézier
    const cp1 = { lat: start.lat + dy * 0.33 + perpY, lng: start.lng + dx * 0.33 + perpX };
    const cp2 = { lat: start.lat + dy * 0.66 - perpY * 0.5, lng: start.lng + dx * 0.66 - perpX * 0.5 };

    for (let i = 0; i <= numPoints; i++) {
      const t = i / numPoints;
      const u = 1 - t;
      // Cubic Bézier: B(t) = (1-t)³·P0 + 3(1-t)²·t·P1 + 3(1-t)·t²·P2 + t³·P3
      const lat = u*u*u*start.lat + 3*u*u*t*cp1.lat + 3*u*t*t*cp2.lat + t*t*t*end.lat;
      const lng = u*u*u*start.lng + 3*u*u*t*cp1.lng + 3*u*t*t*cp2.lng + t*t*t*end.lng;
      points.push({ lat, lng });
    }
    return points;
  }

  // ── Random destination fallback within ~2 km of city center ──
  function getRandomDestination() {
    const CENTER = { lat: 7.1254, lng: -73.1198 };
    return {
      lat: CENTER.lat + (Math.random() - 0.5) * 0.016, // ±0.008
      lng: CENTER.lng + (Math.random() - 0.5) * 0.016
    };
  }

  // ── Custom SVG Motorcycle Icon ──
  const MOTO_SVG = `
    <svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
      <circle cx="18.5" cy="17.5" r="3.5"/>
      <circle cx="5.5" cy="17.5" r="3.5"/>
      <path d="M15 6a1 1 0 1 0 0-2 1 1 0 0 0 0 2zm-3 11.5V14l-3-3 4-3 2 3h2"/>
      <path d="M5.5 17.5h0"/>
    </svg>`;

  // ── Custom Icon Factory ──
  function createDivIcon(className, content) {
    return L.divIcon({
      className: '',
      html: `<div class="${className}">${content}</div>`,
      iconSize: [40, 40],
      iconAnchor: [20, 20],
      popupAnchor: [0, -25]
    });
  }

  // ── Smooth Interpolation Helper ──
  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothMove(marker, from, to, duration, onComplete) {
    const startTime = performance.now();

    function animate(now) {
      const elapsed = now - startTime;
      const t = Math.min(elapsed / duration, 1);
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - t, 3);

      const lat = lerp(from.lat, to.lat, eased);
      const lng = lerp(from.lng, to.lng, eased);
      marker.setLatLng([lat, lng]);

      if (t < 1) {
        requestAnimationFrame(animate);
      } else {
        if (onComplete) onComplete();
      }
    }
    requestAnimationFrame(animate);
  }

  // ══════════════════════════════════════════════════════════
  //  MAIN INIT — resolve coordinates, build map, animate
  // ══════════════════════════════════════════════════════════
  async function initTracking() {

    // ── 1. Determine DESTINATION (from order address or fallback) ──
    let destination = null;
    let orderData = {};
    try {
      orderData = JSON.parse(localStorage.getItem('barrioya_last_order') || '{}');
    } catch (_) { /* ignore */ }

    const address = orderData.address || null;

    if (address) {
      console.log('[tracking] Geocoding address:', address);
      destination = await geocodeAddress(address);
    }

    if (!destination) {
      console.log('[tracking] Using random destination fallback');
      destination = getRandomDestination();
    }

    // ── 2. Determine ORIGIN (match shop name or pick random store) ──
    let origin = null;
    let storeName = 'Tienda';

    if (orderData.shop) {
      // Try to find a store whose name matches the order's shop
      const match = STORES.find(s =>
        s.name.toLowerCase().includes(orderData.shop.toLowerCase()) ||
        orderData.shop.toLowerCase().includes(s.name.toLowerCase())
      );
      if (match) {
        origin = { lat: match.lat, lng: match.lng };
        storeName = match.name;
      }
    }

    if (!origin) {
      // Pick a random store from the list
      const picked = STORES[Math.floor(Math.random() * STORES.length)];
      origin = { lat: picked.lat, lng: picked.lng };
      storeName = picked.name;
    }

    console.log('[tracking] Origin:', storeName, origin);
    console.log('[tracking] Destination:', destination);

    // ── 3. Generate route waypoints ──
    const ROUTE_POINTS = await generateRoute(origin, destination, 40);

    // ── 4. Initialize Leaflet Map (centered on Bucaramanga) ──
    const midLat = (origin.lat + destination.lat) / 2;
    const midLng = (origin.lng + destination.lng) / 2;

    const map = L.map('map', {
      zoomControl: true,
      attributionControl: true
    }).setView([midLat, midLng], 15);

    // OpenStreetMap Tiles (free, no API key needed)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19
    }).addTo(map);

    // ── 5. Markers ──
    // Origin marker (restaurant/store)
    const originMarker = L.marker([origin.lat, origin.lng], {
      icon: createDivIcon('marker-origin', '🏪')
    }).addTo(map).bindPopup(`<strong>${storeName}</strong><br>Punto de recogida`);

    // Destination marker (customer)
    const destMarker = L.marker([destination.lat, destination.lng], {
      icon: createDivIcon('marker-destination', '📍')
    }).addTo(map).bindPopup('<strong>Tu ubicación</strong><br>Punto de entrega');

    // Driver marker — uses custom SVG motorcycle
    const driverMarker = L.marker([ROUTE_POINTS[0].lat, ROUTE_POINTS[0].lng], {
      icon: createDivIcon('marker-driver', MOTO_SVG),
      zIndexOffset: 1000
    }).addTo(map).bindPopup('<strong>Carlos Ramírez</strong><br>Tu domiciliario');

    // ── 6. Draw Route Line (remaining path — dashed) ──
    const routeLatLngs = ROUTE_POINTS.map(p => [p.lat, p.lng]);
    const routeLine = L.polyline(routeLatLngs, {
      color: '#00C853',
      weight: 5,
      opacity: 0.35,
      dashArray: '10, 8',
      lineCap: 'round'
    }).addTo(map);

    // Traveled path (solid, glowing)
    const traveledLine = L.polyline([], {
      color: '#00C853',
      weight: 6,
      opacity: 1,
      lineCap: 'round'
    }).addTo(map);

    // Fit map to show entire route
    const bounds = L.latLngBounds(routeLatLngs);
    map.fitBounds(bounds.pad(0.15));

    // ── 7. Tracking Simulation ──
    let currentPointIndex = 0;
    const totalPoints = ROUTE_POINTS.length;
    const MOVE_INTERVAL = 2000;   // ms between movements
    const SMOOTH_DURATION = 1600; // ms for smooth animation
    const ETA_START = 12;         // minutes

    const etaValueEl = document.getElementById('etaValue');
    const statusTimeline = document.getElementById('statusTimeline');

    function updateETA() {
      const remaining = totalPoints - currentPointIndex - 1;
      const etaMin = Math.max(1, Math.round((remaining / totalPoints) * ETA_START));

      if (etaValueEl) {
        etaValueEl.innerHTML = `${etaMin} <span>min</span>`;
      }
    }

    function updateStatus(step) {
      const steps = statusTimeline.querySelectorAll('.status-step');
      const stepMap = { confirmed: 0, preparing: 1, onway: 2, delivered: 3 };
      const idx = stepMap[step];

      steps.forEach((s, i) => {
        s.classList.remove('completed', 'active', 'pending');
        const timeP = s.querySelector('.status-info p');
        
        if (i < idx) {
          s.classList.add('completed');
          s.querySelector('.status-dot').textContent = '✓';
          if (timeP && timeP.textContent.includes('AM')) {
             // Keep hardcoded times for past steps if they exist, or update them
          }
        } else if (i === idx) {
          s.classList.add('active');
          if (timeP && i === 2) timeP.textContent = 'Carlos está en camino';
        } else {
          s.classList.add('pending');
        }
      });
    }

    function animateDriver() {
      if (currentPointIndex >= totalPoints - 1) {
        // Arrived!
        updateStatus('delivered');
        if (etaValueEl) {
          etaValueEl.innerHTML = '¡Llegó! 🎉';
          etaValueEl.style.fontSize = '1.5rem';
        }

        // Update the panel header
        const panelHeader = document.querySelector('.panel-header h2');
        if (panelHeader) {
          panelHeader.textContent = '¡Tu pedido ha llegado! 🎉';
        }

        // Update delivered step info
        const deliveredStep = statusTimeline.querySelector('[data-step="delivered"]');
        if (deliveredStep) {
          deliveredStep.classList.remove('pending', 'active');
          deliveredStep.classList.add('completed');
          deliveredStep.querySelector('.status-dot').textContent = '✓';
          const deliveredP = document.getElementById('deliveredTime');
          if (deliveredP) deliveredP.textContent = new Date().toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' });
        }

        // Confetti-like celebration pulse
        const etaCard = document.querySelector('.eta-card');
        if (etaCard) {
          etaCard.style.background = 'linear-gradient(135deg, #C8E6C9, #A5D6A7)';
          etaCard.style.animation = 'celebratePulse 0.6s ease';
        }
        return;
      }

      const fromPoint = ROUTE_POINTS[currentPointIndex];
      currentPointIndex++;
      const toPoint = ROUTE_POINTS[currentPointIndex];

      // Smooth CSS-like movement via requestAnimationFrame
      smoothMove(driverMarker, fromPoint, toPoint, SMOOTH_DURATION, () => {
        // Update traveled path
        const traveled = ROUTE_POINTS.slice(0, currentPointIndex + 1).map(p => [p.lat, p.lng]);
        traveledLine.setLatLngs(traveled);

        // Softly center map on driver if near edge
        const driverLatLng = driverMarker.getLatLng();
        const mapBounds = map.getBounds();
        const padded = mapBounds.pad(-0.2); // Inner bounds
        if (!padded.contains(driverLatLng)) {
          map.panTo(driverLatLng, { animate: true, duration: 0.8 });
        }

        updateETA();
      });

      // Schedule next movement
      setTimeout(animateDriver, MOVE_INTERVAL);
    }

    // ── 8. Start simulation ──
    updateStatus('onway');
    updateETA();

    // FIX: Invalidate map size to prevent gray areas
    setTimeout(() => {
      map.invalidateSize();
    }, 500);

    setTimeout(() => {
      animateDriver();
    }, 2000);

    // ── Resize Handler (fix Leaflet rendering on resize) ──
    window.addEventListener('resize', () => {
      setTimeout(() => map.invalidateSize(), 100);
    });

  } // end initTracking

  // ══════════════════════════════════════════════════════════
  //  Launch the dynamic tracking system
  // ══════════════════════════════════════════════════════════
  initTracking();

  // ── Google Maps Fallback (ready for future API key) ──
  // To switch to Google Maps:
  // 1. Add <script src="https://maps.googleapis.com/maps/api/js?key=YOUR_KEY&libraries=places,directions"> in HTML
  // 2. Call initGoogleMaps() instead of Leaflet init
  // 3. Use google.maps.Map, google.maps.Marker, google.maps.DirectionsService
  //
  // function initGoogleMaps() {
  //   const map = new google.maps.Map(document.getElementById('map'), {
  //     center: { lat: 7.1140, lng: -73.1100 },
  //     zoom: 15,
  //     styles: [/* custom map styles */]
  //   });
  //   const directionsService = new google.maps.DirectionsService();
  //   const directionsRenderer = new google.maps.DirectionsRenderer({ map });
  //   // ... rest of Google Maps implementation
  // }

  // ── WebSocket Ready (for backend integration) ──
  // function connectWebSocket(orderId) {
  //   const ws = new WebSocket(`wss://api.barrioYa.com/tracking/${orderId}`);
  //   ws.onmessage = (event) => {
  //     const data = JSON.parse(event.data);
  //     driverMarker.setLatLng([data.lat, data.lng]);
  //     updateETA(data.eta);
  //     updateStatus(data.status);
  //   };
  //   ws.onclose = () => setTimeout(() => connectWebSocket(orderId), 3000);
  // }

});
