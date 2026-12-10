/* ==========================================================
   BarrioYa — Checkout JavaScript
   Payment method selection, card formatting, simulated payment
   Reads cart from CartManager (localStorage)
   ========================================================== */

function initCheckout() {

  const paymentMethods = document.querySelectorAll('.payment-method');
  const payBtn = document.getElementById('payBtn');
  const checkoutLayout = document.getElementById('checkoutLayout');
  const paymentForm = document.getElementById('paymentForm');
  const checkoutSuccess = document.getElementById('checkoutSuccess');
  const orderSidebar = document.querySelector('.order-sidebar');
  const checkoutHeader = document.querySelector('.checkout-header');

  let selectedMethod = 'nequi';

  function updateAllPayButtons(options) {
    const buttons = document.querySelectorAll('.pay-btn');
    buttons.forEach(btn => {
      if (options.disabled !== undefined) {
        btn.disabled = options.disabled;
        if (options.disabled) {
          btn.style.opacity = '0.5';
          btn.style.cursor = 'not-allowed';
          btn.style.transform = 'none';
          btn.style.boxShadow = 'none';
        } else {
          btn.style.opacity = '';
          btn.style.cursor = '';
        }
      }
      if (options.html !== undefined) {
        btn.innerHTML = options.html;
      }
      if (options.background !== undefined) {
        btn.style.background = options.background;
      }
      if (options.transform !== undefined) {
        btn.style.transform = options.transform;
      }
    });
  }

  // ══════════════════════════════════════
  // RENDER ORDER FROM CART (localStorage)
  // ══════════════════════════════════════

  function formatPrice(price) {
    return '$' + price.toLocaleString('es-CO');
  }

  function escapeHtml(str) {
    return String(str ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  window.renderOrderFromCart = renderOrderFromCart;

  function resetCheckoutUI() {
    if (paymentForm) paymentForm.style.display = '';
    if (orderSidebar) orderSidebar.style.display = '';
    if (checkoutHeader) checkoutHeader.style.display = '';
    if (checkoutSuccess) checkoutSuccess.classList.remove('show');
    
    updateAllPayButtons({
      disabled: false,
      background: '',
      transform: '',
      html: `
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
        </svg>
        Confirmar pedido
      `
    });
  }

  function renderOrderFromCart() {
    const cart = window.cartManager;
    
    // Si el carrito está vacío, renderizamos un estado vacío amigable
    if (!cart || cart.isEmpty()) {
      resetCheckoutUI();
      const orderCard = document.querySelector('.order-card');
      if (orderCard) {
        orderCard.innerHTML = `
          <h2>🛒 Tu pedido</h2>
          <div style="text-align: center; padding: 2rem 1rem;">
            <p style="color: var(--color-text-light); margin-bottom: 1.2rem; font-size: 0.9rem;">Tu carrito está vacío</p>
            <a href="servicios.html" class="btn btn-primary" style="font-size: 0.8rem; padding: 0.6rem 1.2rem; text-decoration: none; display: inline-flex; align-items: center; gap: 0.5rem;">
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>
              Ir a servicios
            </a>
          </div>
        `;
      }
      updateAllPayButtons({
        disabled: true,
        html: `
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
          Carrito vacío
        `
      });
      return;
    }

    resetCheckoutUI(); // Siempre resetear antes de renderizar un nuevo pedido

    const orderCard = document.querySelector('.order-card');
    if (!orderCard) return;

    const subtotal = cart.getSubtotal();
    const deliveryFee = cart.hasProducts() ? CartManager.DELIVERY_FEE : 0;
    const total = cart.getTotal();

    // Build items HTML
    const itemsHTML = cart.items.map(item => `
      <div class="checkout-item">
        <div class="item-name">
          <span class="item-qty">${item.qty}x</span> ${escapeHtml(item.emoji)} ${escapeHtml(item.name)}
        </div>
        <div>${formatPrice(item.price * item.qty)}</div>
      </div>
    `).join('');

    // Render full order card including the sidebar pay button
    orderCard.innerHTML = `
      <h2>🛒 Tu pedido</h2>
      ${cart.businessName ? `<div class="shop-name">🏪 ${escapeHtml(cart.businessName)}</div>` : ''}
      ${itemsHTML}
      <div class="summary-divider"></div>
      <div class="summary-row">
        <span>Subtotal</span>
        <span>${formatPrice(subtotal)}</span>
      </div>
      <div class="summary-row">
        <span>Envío</span>
        <span>${deliveryFee > 0 ? formatPrice(deliveryFee) : 'Sin costo'}</span>
      </div>
      <div class="summary-row total">
        <span>Total</span>
        <span id="checkoutTotal">${formatPrice(total)}</span>
      </div>
      <div class="delivery-info">
        📍 Completa tu dirección para coordinar la entrega
      </div>
      <button class="pay-btn pay-btn--sidebar" disabled style="opacity: 0.5; cursor: not-allowed;">
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
        </svg>
        Confirmar pedido ${formatPrice(total)}
      </button>
    `;

    // Sync all pay buttons
    updateAllPayButtons({
      disabled: false,
      html: `
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
        </svg>
        Confirmar pedido ${formatPrice(total)}
      `
    });
  }

  // Escuchar cambios en el carrito para re-renderizar el checkout si es necesario
  if (window.cartManager) {
    window.cartManager.onChange(() => {
      const checkoutView = document.getElementById('checkout-view');
      if (checkoutView && checkoutView.classList.contains('active')) {
        renderOrderFromCart();
      }
    });
  }

  renderOrderFromCart();

  // ── Payment Method Selection ──
  if (paymentMethods && paymentMethods.length > 0) {
    paymentMethods.forEach(method => {
      method.addEventListener('click', () => {
        paymentMethods.forEach(m => m.classList.remove('selected'));
        method.classList.add('selected');
        selectedMethod = method.dataset.method;
      });
    });
  }

  // ── Confirm Button (Event Delegation) ──
  document.addEventListener('click', async (e) => {
    const btn = e.target.closest('.pay-btn');
    if (!btn) return;

    e.preventDefault();
    if (btn.disabled) return;

    const buyerNameEl = document.getElementById('buyerName');
    const buyerPhoneEl = document.getElementById('buyerPhone');
    const buyerAddressEl = document.getElementById('buyerAddress');
    const buyerNeighborhoodEl = document.getElementById('buyerNeighborhood');
    const buyerName = buyerNameEl ? buyerNameEl.value.trim() : '';
    const buyerPhone = buyerPhoneEl ? buyerPhoneEl.value.trim() : '';
    const buyerAddress = buyerAddressEl ? buyerAddressEl.value.trim() : '';
    const buyerNeighborhood = buyerNeighborhoodEl ? buyerNeighborhoodEl.value.trim() : '';

    if (!buyerName || !buyerPhone || !buyerAddress) {
      alert('Por favor completa tu nombre, celular y dirección de entrega');
      return;
    }

    const fullAddress = buyerNeighborhood
      ? `${buyerAddress}, ${buyerNeighborhood}`
      : buyerAddress;

    // Estética Premium de Procesamiento en ambos botones
    updateAllPayButtons({
      disabled: true,
      transform: 'scale(0.96)',
      html: `
        <svg class="checkout-spin" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>
        </svg>
        Confirmando pedido...
      `
    });

    // Inyectar estilos de spinner si no están
    if (!document.getElementById('checkoutSpinStyle')) {
      const style = document.createElement('style');
      style.id = 'checkoutSpinStyle';
      style.textContent = `@keyframes checkoutSpin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } } .checkout-spin { animation: checkoutSpin 1s linear infinite; vertical-align: middle; margin-right: 0.4rem; }`;
      document.head.appendChild(style);
    }

    // ── Handoff Híbrido: API + WhatsApp ──
    let orderId = `BY-${Date.now().toString().slice(-8)}`;
    const API_BASE = window.API_BASE_URL || '';

    try {
      const buyerEmailEl = document.getElementById('buyerEmail');
      const buyerEmail = buyerEmailEl ? buyerEmailEl.value.trim() : '';

      const orderData = window.cartManager.generateOrderJSON();
      orderData.order_id = orderId;
      orderData.customer = {
        name: buyerName,
        phone: buyerPhone,
        email: buyerEmail,
        payment_method: selectedMethod,
        address: fullAddress,
      };
      
      const response = await fetch(`${API_BASE}/api/pedidos`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(orderData)
      });
      
      if (!response.ok) {
        const errBody = await response.json().catch(() => ({}));
        throw new Error(errBody.detail || 'Error en el servidor');
      }
      
      const result = await response.json();
      orderId = result.order_id;
      if (typeof window.barrioyaTrack === 'function') {
        window.barrioyaTrack('purchase', {
          transaction_id: orderId,
          value: orderData.total || 0,
          currency: 'COP',
          payment_type: selectedMethod,
        });
      }

      // Si el usuario eligió pago digital y Wompi está configurado en servidor, abrir widget
      let wompiResult = { usedWidget: false };
      if (selectedMethod !== 'efectivo') {
        wompiResult = await maybeOpenWompiWidget(
          API_BASE,
          orderId,
          orderData.total || 0,
          buyerEmail,
          buyerName,
          buyerPhone
        );
      }

      updateAllPayButtons({
        background: '#00C853',
        html: `¡Pedido Confirmado!`
      });

      // Guardar último pedido para tracking
      try {
        const cartSnapshot = window.cartManager.getItems ? window.cartManager.getItems() : (window.cartManager.items || []);
        const items = cartSnapshot.map(it => ({
          name: it.name,
          quantity: it.qty ?? it.quantity ?? 1,
          price: it.price,
        }));
        const subtotal = orderData.subtotal ?? items.reduce((s, it) => s + (it.price * it.quantity), 0);
        const deliveryFee = orderData.delivery_fee ?? 0;
        const lastOrder = {
          id: orderId,
          items,
          subtotal,
          delivery: deliveryFee,
          total: orderData.total ?? (subtotal + deliveryFee),
          shop: orderData.business || window.cartManager.businessName || '',
          address: fullAddress,
          customer: orderData.customer,
          fecha: new Date().toISOString()
        };
        localStorage.setItem('barrioya_last_order', JSON.stringify(lastOrder));
      } catch (e) { console.warn('[checkout] no se pudo guardar last_order', e); }

      await new Promise(resolve => setTimeout(resolve, 600));

      // 1. Limpiar datos
      if (window.limpiarCheckout) {
        window.limpiarCheckout();
      } else if (window.cartManager) {
        window.cartManager.clear();
      }

      // 2. Pantalla de éxito
      if (paymentForm) paymentForm.style.display = 'none';
      if (orderSidebar) orderSidebar.style.display = 'none';
      if (checkoutHeader) checkoutHeader.style.display = 'none';
      if (checkoutLayout) {
        checkoutLayout.style.display = 'block'; // Ocupar todo el ancho
      }
      if (checkoutSuccess) {
        checkoutSuccess.classList.add('show');
        checkoutSuccess.style.display = 'block'; // Asegurar visibilidad
      }

      const successP = document.getElementById('successMessage');
      if (successP) {
        if (wompiResult.usedWidget) {
          successP.innerHTML = `Tu pedido <strong>#${orderId}</strong> fue registrado (pago Wompi: <strong>${wompiResult.transactionStatus}</strong>). <br> Ya puedes seguirlo en tiempo real.`;
        } else {
          successP.innerHTML = `Tu pedido <strong>#${orderId}</strong> ha sido confirmado. <br> Abriendo WhatsApp para coordinar tu entrega...`;
        }
      }

      const trackingBtn = document.getElementById('successTrackingBtn');
      if (trackingBtn) {
        trackingBtn.setAttribute('href', `tracking.html?order=${encodeURIComponent(orderId)}`);
      }

      // 3. WhatsApp Deep Link con detalle completo del pedido (automático salvo cuando pagó por widget Wompi)
      const itemsSummary = (orderData.items || [])
        .map(it => `• ${it.quantity}x ${it.name} (${formatPrice(it.total)})`)
        .join('\n');
      const waLines = [
        `Hola BarrioYa! 👋 Acabo de confirmar el pedido *#${orderId}*`,
        orderData.business ? `🏪 *Comercio:* ${orderData.business}` : '',
        itemsSummary ? `\n📦 *Detalle:*\n${itemsSummary}` : '',
        `\n💰 *Total:* ${formatPrice(orderData.total)}`,
        `💳 *Pago:* ${selectedMethod.toUpperCase()}`,
        `👤 *Cliente:* ${buyerName} (${buyerPhone})`,
        `📍 *Dirección:* ${fullAddress}`,
      ].filter(Boolean).join('\n');
      const waMessage = encodeURIComponent(waLines);
      const waPhone = window.BARYO_PHONE || '573046279171';
      const waURL = `https://wa.me/${waPhone}?text=${waMessage}`;

      if (!wompiResult.usedWidget) {
        setTimeout(() => {
          window.open(waURL, '_blank');
        }, 1500);
      }

    } catch (error) {
      console.error("Error completo:", error);
      alert(`❌ Error al procesar el pedido: ${error.message}. Intenta de nuevo en unos segundos.`);
      updateAllPayButtons({
        disabled: false,
        html: "Reintentar pedido"
      });
    }

    window.scrollTo({ top: 0, behavior: 'smooth' });
  });

  // ── Wompi Widget Integration (Fase 2) ──
  function loadWompiWidgetScript() {
    if (window.WidgetCheckout) return Promise.resolve(true);
    return new Promise((resolve) => {
      const existing = document.querySelector('script[src*="checkout.wompi.co/widget.js"]');
      if (existing) {
        existing.addEventListener('load', () => resolve(Boolean(window.WidgetCheckout)), { once: true });
        existing.addEventListener('error', () => resolve(false), { once: true });
        return;
      }
      const s = document.createElement('script');
      s.src = 'https://checkout.wompi.co/widget.js';
      s.async = true;
      s.onload = () => resolve(Boolean(window.WidgetCheckout));
      s.onerror = () => resolve(false);
      document.head.appendChild(s);
    });
  }

  async function maybeOpenWompiWidget(API_BASE, orderId, amountCop, buyerEmail, buyerName, buyerPhone) {
    try {
      const res = await fetch(`${API_BASE}/api/pagos/wompi-signature`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          reference: orderId,
          amount_cop: Math.max(1000, Math.round(Number(amountCop) || 0)),
        }),
      });
      if (!res.ok) return { usedWidget: false };
      const sig = await res.json();
      if (!sig || !sig.configured) return { usedWidget: false };

      const loaded = await loadWompiWidgetScript();
      if (!loaded || typeof window.WidgetCheckout !== 'function') {
        return { usedWidget: false };
      }

      return await new Promise((resolve) => {
        const checkout = new window.WidgetCheckout({
          currency: sig.currency || 'COP',
          amountInCents: sig.amount_in_cents,
          reference: sig.reference,
          publicKey: sig.public_key,
          signature: { integrity: sig.signature },
          redirectUrl: `${window.location.origin}/tracking.html?order=${encodeURIComponent(orderId)}`,
          customerData: {
            email: buyerEmail || undefined,
            fullName: buyerName,
            phoneNumber: String(buyerPhone || '').replace(/\D/g, ''),
            phoneNumberPrefix: '+57',
          },
        });
        checkout.open((result) => {
          const status = result && result.transaction && result.transaction.status
            ? result.transaction.status
            : 'PENDING';
          resolve({ usedWidget: true, transactionStatus: status });
        });
      });
    } catch (e) {
      console.warn('[checkout] Wompi fallback a WhatsApp:', e);
      return { usedWidget: false };
    }
  }
  // ── Success Home Button ──
  const successHomeBtn = document.getElementById('successHomeBtn');
  if (successHomeBtn) {
    successHomeBtn.addEventListener('click', (e) => {
      // Si estamos en checkout.html y vamos a index.html, no prevenimos (navegación real)
      if (window.location.pathname.includes('checkout.html')) {
        return; 
      }
      
      // Si es una SPA, reseteamos UI
      e.preventDefault();
      resetCheckoutUI();
      const homeView = document.getElementById('home-view');
      const checkoutView = document.getElementById('checkout-view');
      if (homeView && checkoutView) {
        checkoutView.classList.remove('active');
        checkoutView.style.display = 'none';
        homeView.classList.add('active');
        homeView.style.display = 'block';
        window.location.hash = 'home';
      }
    });
  }

}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initCheckout);
} else {
  initCheckout();
}
