/* ==========================================================
   BarrioYa — Asistente Conversacional Web (v3 · Motor Real)
   Conectado directamente a POST /api/bot/chat (el mismo motor
   NLP + catálogo vivo + pedidos reales de WhatsApp Cloud API).
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const messagesContainer = document.getElementById('messagesContainer');
  const quickRepliesContainer = document.getElementById('quickRepliesContainer');
  const chatInput = document.getElementById('chatInput');
  const sendBtn = document.getElementById('sendBtn');
  const typingIndicator = document.getElementById('typingIndicator');
  const statusText = document.getElementById('statusText');
  const liveCartBar = document.getElementById('botLiveCartBar');
  const liveCartInfo = document.getElementById('botLiveCartInfo');
  const cartConfirmBtn = document.getElementById('botCartConfirmBtn');
  const cartClearBtn = document.getElementById('botCartClearBtn');
  const resetBtn = document.getElementById('botResetBtn');
  const locBtn = document.getElementById('botLocationBtn');
  const locPicker = document.getElementById('botLocationPicker');
  const locClose = document.getElementById('botLocClose');
  const useGpsBtn = document.getElementById('botUseGpsBtn');

  if (!messagesContainer || !chatInput || !sendBtn) return;

  const API_BASE = (window.API_BASE_URL || '').replace(/\/$/, '');
  const WA_PHONE = window.BARYO_PHONE || '573046279171';

  // ID de sesión estable por pestaña
  let sessionId = sessionStorage.getItem('barrioya_bot_session');
  if (!sessionId) {
    sessionId = 'web-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
    sessionStorage.setItem('barrioya_bot_session', sessionId);
  }

  let sending = false;
  let lastConfirmedOrderId = null;

  function getTime() {
    return new Date().toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' });
  }

  function formatPrice(price) {
    return '$' + (price || 0).toLocaleString('es-CO');
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  /** Convierte formato WhatsApp (*negrita*, saltos de línea, URLs de tracking) de forma segura */
  function formatWhatsAppText(raw) {
    let html = escapeHtml(raw);
    html = html.replace(/\*([^*\n]+)\*/g, '<strong>$1</strong>');
    html = html.replace(
      /(https?:\/\/[^\s<]+)/g,
      (url) => {
        // Si es link a tracking.html en el mismo sitio, abrir ruta relativa para que funcione en local y prod
        const trackMatch = url.match(/tracking\.html(?:\?order=BY-\d{8})?/);
        const href = trackMatch ? trackMatch[0] : url;
        return `<a href="${href}" style="color:#00A844;text-decoration:underline;font-weight:600;">👉 ${trackMatch ? 'Ver seguimiento en vivo' : url}</a>`;
      }
    );
    html = html.replace(/\n/g, '<br>');
    return html;
  }

  function renderOrderCard(orderData) {
    const itemsHtml = (orderData.items || []).map(item => `
      <div class="order-card-item">
        <span class="item-qty">${item.cantidad}x</span>
        <span class="item-name">${escapeHtml(item.producto)}</span>
        <span class="item-price">${formatPrice(item.precio)}</span>
      </div>`).join('');

    return `
      <div class="premium-order-card">
        <div class="order-card-header">
          <span class="order-id">#${escapeHtml(orderData.pedido)}</span>
          <h3>🏠 ${escapeHtml(orderData.negocio)}</h3>
        </div>
        <div class="order-card-body">
          <div class="order-items-list">${itemsHtml}</div>
          <div class="order-totals">
            <div class="total-row"><span>Subtotal</span><span>${formatPrice(orderData.subtotal)}</span></div>
            <div class="total-row"><span>Envío</span><span>${orderData.envio > 0 ? formatPrice(orderData.envio) : 'Sin costo'}</span></div>
            <div class="total-row highlight-total"><span>Total a Pagar</span><span>${formatPrice(orderData.total)}</span></div>
          </div>
        </div>
        <div class="order-card-footer">
          <div class="delivery-info">
            <p><strong>📍 Entrega:</strong> ${escapeHtml(orderData.direccion)}</p>
            <p><strong>💳 Pago:</strong> ${escapeHtml(orderData.metodo_pago || 'Contra entrega')}</p>
          </div>
        </div>
      </div>`;
  }

  function renderMenuChips(menuItems) {
    if (!Array.isArray(menuItems) || !menuItems.length) return '';
    return `<div class="bot-menu-grid">${menuItems.slice(0, 8).map(it =>
      `<button type="button" class="bot-menu-chip" data-add-item="${escapeHtml(it.name)}">${escapeHtml(it.emoji || '🛍️')} ${escapeHtml(it.name)} · ${formatPrice(it.price)}</button>`
    ).join('')}</div>`;
  }

  function renderNearbyCards(nearby) {
    if (!Array.isArray(nearby) || !nearby.length) return '';
    return `<div class="bot-nearby-grid">${nearby.slice(0, 6).map(b => {
      const distClass = b.within_radius ? 'bot-nearby-dist--near' : 'bot-nearby-dist--far';
      const itemsText = (b.matching_items || [])
        .slice(0, 2)
        .map(it => `${escapeHtml(it.emoji || '')} ${escapeHtml(it.name)} (${formatPrice(it.price)})`)
        .join(' · ');
      return `
        <div class="bot-nearby-card">
          <div class="bot-nearby-head">
            <span class="bot-nearby-name">${escapeHtml(b.emoji || '🏪')} ${escapeHtml(b.name)}</span>
            <span class="bot-nearby-dist ${distClass}">📍 ${escapeHtml(b.distance_label)}</span>
          </div>
          <div class="bot-nearby-meta">📌 ${escapeHtml(b.address || b.zone)} · ~${b.eta_min} min</div>
          <div class="bot-nearby-meta">🕒 ${escapeHtml(b.hours || 'Abierto hoy')}</div>
          ${itemsText ? `<div class="bot-nearby-items">${itemsText}</div>` : ''}
          <button type="button" class="bot-nearby-btn" data-open-biz="${escapeHtml(b.id)}" data-biz-name="${escapeHtml(b.name)}">Ver menú / Pedir →</button>
        </div>`;
    }).join('')}</div>`;
  }

  function smoothScrollToBottom() {
    messagesContainer.scrollTo({ top: messagesContainer.scrollHeight, behavior: 'smooth' });
  }

  function addMessage(content, type = 'bot', isHtml = false) {
    const msg = document.createElement('div');
    msg.className = `bot-msg ${type}`;
    msg.innerHTML = `${isHtml ? content : escapeHtml(content)}<div class="time">${getTime()}</div>`;
    messagesContainer.appendChild(msg);
    smoothScrollToBottom();
  }

  let typingBubble = null;
  function showTyping() {
    if (typingIndicator) typingIndicator.classList.add('show');
    if (statusText) statusText.style.display = 'none';
    if (!typingBubble) {
      typingBubble = document.createElement('div');
      typingBubble.className = 'bot-msg bot bot-typing-bubble';
      typingBubble.innerHTML = '<div class="bot-typing-dots"><span></span><span></span><span></span></div>';
    }
    messagesContainer.appendChild(typingBubble);
    smoothScrollToBottom();
  }

  function hideTyping() {
    if (typingIndicator) typingIndicator.classList.remove('show');
    if (statusText) statusText.style.display = 'block';
    if (typingBubble && typingBubble.parentNode) {
      typingBubble.parentNode.removeChild(typingBubble);
    }
  }

  function updateLiveCartBar(cart) {
    if (!liveCartBar || !liveCartInfo) return;
    if (!cart || !cart.count || cart.count <= 0) {
      liveCartBar.style.display = 'none';
      return;
    }
    liveCartBar.style.display = 'flex';
    liveCartInfo.textContent = `🛒 ${cart.count} ${cart.count === 1 ? 'ítem' : 'ítems'} (${cart.business}) · Total ${formatPrice(cart.total)}`;
  }

  function showQuickReplies(options) {
    if (!quickRepliesContainer) return;
    quickRepliesContainer.innerHTML = '';
    if (!Array.isArray(options) || !options.length) return;

    const wrapper = document.createElement('div');
    wrapper.className = 'bot-quick-replies';
    options.forEach(opt => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'bot-quick-reply-btn';
      btn.textContent = opt.label;
      btn.addEventListener('click', () => {
        quickRepliesContainer.innerHTML = '';
        sendToBot(opt.value || opt.label, opt.label);
      });
      wrapper.appendChild(btn);
    });
    quickRepliesContainer.appendChild(wrapper);
    smoothScrollToBottom();
  }

  async function sendToBot(messageValue, displayLabel = null, locationPayload = null) {
    const text = String(messageValue || '').trim();
    if ((!text && !locationPayload) || sending) return;
    sending = true;

    addMessage(displayLabel || text || `📍 ${locationPayload.label}`, 'user');
    if (quickRepliesContainer) quickRepliesContainer.innerHTML = '';
    if (locPicker) locPicker.style.display = 'none';
    showTyping();

    try {
      const reqBody = {
        session_id: sessionId,
        message: text,
        sender_name: 'Vecino',
      };
      if (locationPayload && locationPayload.lat != null && locationPayload.lng != null) {
        reqBody.lat = locationPayload.lat;
        reqBody.lng = locationPayload.lng;
        reqBody.location_label = locationPayload.label || '';
      }

      const resp = await fetch(`${API_BASE}/api/bot/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(reqBody),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();

      hideTyping();
      updateLiveCartBar(data.cart);

      if (data.order_card) {
        addMessage(
          `📋 <strong>Resumen de tu pedido:</strong><br><br>${renderOrderCard(data.order_card)}<br>¿Confirmas el pedido? 🎯`,
          'bot',
          true
        );
      } else if (Array.isArray(data.nearby_businesses) && data.nearby_businesses.length) {
        if (typeof window.barrioyaTrack === 'function') {
          window.barrioyaTrack('bot_nearby_search', {
            location: data.user_location ? data.user_location.label : '',
            results: data.nearby_businesses.length,
          });
        }
        const locTitle = data.user_location ? escapeHtml(data.user_location.label) : 'tu ubicación';
        const in2km = data.nearby_businesses.filter(b => b.within_radius).length;
        const headerHtml =
          `📍 <strong>Páginas Amarillas cerca de ${locTitle}</strong><br>` +
          `<span style="font-size:0.84rem;color:#4B5563;">${in2km} comercios a menos de 2 km (ordenados de más cercano a más lejano):</span>` +
          renderNearbyCards(data.nearby_businesses);
        addMessage(headerHtml, 'bot', true);
      } else {
        const bodyHtml = formatWhatsAppText(data.reply || '') + renderMenuChips(data.menu_items);
        addMessage(bodyHtml, 'bot', true);
      }

      if (data.confirmed_order) {
        const co = data.confirmed_order;
        lastConfirmedOrderId = co.order_id;
        if (typeof window.barrioyaTrack === 'function') {
          window.barrioyaTrack('bot_order_confirmed', {
            transaction_id: co.order_id,
            value: co.total || 0,
            currency: 'COP',
            business: co.business || '',
          });
        }
        try {
          localStorage.setItem('barrioya_last_order', JSON.stringify({
            id: co.order_id,
            items: co.items,
            subtotal: co.subtotal,
            delivery: co.delivery_fee,
            total: co.total,
            shop: co.business,
            address: co.address,
            fecha: co.created_at || new Date().toISOString(),
          }));
        } catch (_) { /* ignore */ }

        const itemsLines = (co.items || [])
          .map(i => `• ${i.quantity}x ${i.name} (${formatPrice(i.price * i.quantity)})`)
          .join('\n');
        const waMsg = encodeURIComponent(
          `Hola BarrioYa! 👋 Confirmé el pedido *#${co.order_id}* en el bot:\n` +
          `🏪 *Comercio:* ${co.business}\n${itemsLines}\n` +
          `💰 *Total:* ${formatPrice(co.total)}\n📍 *Dirección:* ${co.address}`
        );
        const waUrl = `https://wa.me/${WA_PHONE}?text=${waMsg}`;
        addMessage(
          `💬 <a href="${waUrl}" target="_blank" rel="noopener noreferrer" style="color:#00A844;text-decoration:underline;font-weight:700;">Enviar confirmación directa a nuestro WhatsApp →</a>`,
          'bot',
          true
        );
      }

      showQuickReplies(data.quick_replies || []);
    } catch (err) {
      hideTyping();
      console.warn('[bot] Error llamando /api/bot/chat:', err);
      addMessage(
        `No pude conectar con el servidor del asistente en este momento 😅. Puedes escribirnos directo por <a href="https://wa.me/${WA_PHONE}" target="_blank" rel="noopener noreferrer" style="color:#00A844;font-weight:700;">WhatsApp</a> o volver a intentar.`,
        'bot',
        true
      );
      showQuickReplies([{ label: '🔄 Reintentar', value: text }]);
    } finally {
      sending = false;
    }
  }

  // Click en chips de menú o tarjetas "Cerca de ti" dentro de mensajes
  messagesContainer.addEventListener('click', (e) => {
    const chip = e.target.closest('.bot-menu-chip');
    if (chip) {
      const itemName = chip.dataset.addItem;
      if (itemName) sendToBot(itemName, `+ ${itemName}`);
      return;
    }
    const nearbyBtn = e.target.closest('.bot-nearby-btn');
    if (nearbyBtn) {
      const bizId = nearbyBtn.dataset.openBiz;
      const bizName = nearbyBtn.dataset.bizName || bizId;
      if (bizId) sendToBot(`biz:${bizId}`, `🏪 Ver ${bizName}`);
    }
  });

  // Botón 📍 Ubicación y selector rápido de barrios
  if (locBtn && locPicker) {
    locBtn.addEventListener('click', () => {
      locPicker.style.display = locPicker.style.display === 'none' ? 'block' : 'none';
    });
  }
  if (locClose && locPicker) {
    locClose.addEventListener('click', () => { locPicker.style.display = 'none'; });
  }
  document.querySelectorAll('.bot-loc-zone-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const lat = parseFloat(btn.dataset.lat);
      const lng = parseFloat(btn.dataset.lng);
      const label = btn.dataset.label || btn.textContent.trim();
      sendToBot('', `📍 Mi ubicación: ${label}`, { lat, lng, label });
    });
  });
  if (useGpsBtn) {
    useGpsBtn.addEventListener('click', () => {
      if (!navigator.geolocation) {
        addMessage('Tu navegador no soporta GPS. Elige tu barrio arriba 📍', 'bot');
        return;
      }
      useGpsBtn.disabled = true;
      useGpsBtn.textContent = '📡 Ubicando...';
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          useGpsBtn.disabled = false;
          useGpsBtn.textContent = '🎯 Usar mi GPS actual';
          sendToBot('', '📍 Mi ubicación GPS', {
            lat: pos.coords.latitude,
            lng: pos.coords.longitude,
            label: 'Mi ubicación GPS',
          });
        },
        () => {
          useGpsBtn.disabled = false;
          useGpsBtn.textContent = '🎯 Usar mi GPS actual';
          addMessage('No pude acceder al GPS. Toca uno de los barrios de Bucaramanga arriba 📍', 'bot');
        },
        { timeout: 8000 }
      );
    });
  }

  // Click en sugerencias del sidebar
  document.querySelectorAll('.bot-prompt-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      const prompt = btn.dataset.prompt;
      if (prompt) sendToBot(prompt);
    });
  });

  // Live cart bar buttons
  if (cartConfirmBtn) {
    cartConfirmBtn.addEventListener('click', () => sendToBot('confirmar', '✅ Confirmar pedido'));
  }
  if (cartClearBtn) {
    cartClearBtn.addEventListener('click', () => sendToBot('vaciar carrito', '🗑️ Vaciar carrito'));
  }

  // Reset chat button
  if (resetBtn) {
    resetBtn.addEventListener('click', async () => {
      try {
        await fetch(`${API_BASE}/api/bot/reset`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId }),
        });
      } catch (_) { /* ignore */ }
      messagesContainer.innerHTML = '';
      updateLiveCartBar(null);
      initGreeting();
    });
  }

  function handleSendInput() {
    const val = chatInput.value.trim();
    if (!val) return;
    chatInput.value = '';
    sendToBot(val);
  }

  sendBtn.addEventListener('click', handleSendInput);
  chatInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') handleSendInput();
  });

  // Saludo inicial
  async function initGreeting() {
    const params = new URLSearchParams(window.location.search);
    const textParam = params.get('text');

    if (textParam) {
      await sendToBot(decodeURIComponent(textParam));
      return;
    }

    addMessage(
      '¡Hola! 👋 Soy las <strong>Páginas Amarillas inteligentes de BarrioYa</strong>.<br><br>' +
      'Envíame tu <strong>ubicación 📍</strong> para mostrarte qué tiendas, comidas, paseadores o técnicos tienes a menos de 2 km, ' +
      'o pregúntame directo (ej: <em>"¿Dónde compro leche cerca?"</em> o <em>"3 empanadas y 2 jugos"</em>) 👇',
      'bot',
      true
    );

    showQuickReplies([
      { label: '📍 ¿Qué hay cerca de mí?', value: '¿Qué hay cerca de mí?' },
      { label: '🥛 ¿Dónde compro leche cerca?', value: '¿Dónde compro leche cerca?' },
      { label: '🥟 3 empanadas y 2 jugos', value: 'Quiero 3 empanadas de carne y 2 jugos de lulo' },
      { label: '🐾 Paseador de mascotas', value: 'Necesito un paseador de perro' },
    ]);
  }

  initGreeting();
});
