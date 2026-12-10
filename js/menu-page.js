/* ==========================================================
   BarrioYa — Menu/Catalog Page (Servicios)
   Products + Services grid with "Add to Cart" integration
   Covers: Domicilios, Mascotas, Mandados, Técnicos
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {

  // ══════════════════════════════════════
  // FULL SUPERAPP CATALOG
  // ══════════════════════════════════════

  let CATALOG = {};
  
  // Usamos la URL base definida en config.js
  const API_BASE = window.API_BASE_URL || '';

  async function loadCatalog() {
    const grid = document.getElementById('productGrid');
    const tabs = document.getElementById('menuTabs');
    if (!grid || !tabs) return;
    
    // Mostrar Skeletons
    grid.innerHTML = Array(4).fill(0).map(() => `
      <div class="product-card skeleton-card">
        <div class="skeleton-emoji"></div>
        <div class="skeleton-text"></div>
        <div class="skeleton-text short"></div>
        <div class="skeleton-btn"></div>
      </div>
    `).join('');
    tabs.innerHTML = '<div class="skeleton-tabs"></div>';

    try {
      const response = await fetch(`${API_BASE}/api/catalogo`);
      if (!response.ok) throw new Error('Error cargando catálogo');
      const data = await response.json();
      
      // Transformar array de businesses al formato object que usa el frontend
      CATALOG = {}; // Reset
      data.businesses.forEach(biz => {
        CATALOG[biz.id] = {
          name: biz.name,
          emoji: biz.emoji,
          category: biz.category,
          zone: biz.zone,
          items: biz.items
        };
      });
      
      // Crear buscador una vez cargado el catálogo
      initSearchBar();
      renderTabs();
      renderProducts();
    } catch (error) {
      console.warn('Catálogo API no disponible:', error && error.message ? error.message : error);
      grid.innerHTML = `
        <div class="error-container">
          <p class="error-msg">⚠️ No pudimos conectar con el servidor.</p>
          <button class="btn btn-secondary" onclick="location.reload()">Reintentar</button>
        </div>
      `;
    }
  }

  function formatPrice(price) {
    return '$' + price.toLocaleString('es-CO');
  }

  function escapeHtml(str) {
    return String(str ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function isServiceType(type) {
    const val = String(type || '').trim().toLowerCase();
    return val === 'service' || val === 'servicio';
  }

  const container = document.getElementById('productGrid');
  if (!container) return;

  // ── Category filter from URL hash ──
  function getInitialCategory() {
    const hash = window.location.hash.replace('#', '');
    const catMap = { domicilios: 'panaderia', mascotas: 'mascotas', mandados: 'mandados', tecnicos: 'tecnicos' };
    return catMap[hash] || 'panaderia';
  }

  let selectedBusiness = getInitialCategory();

  // ── Initialize Search Bar Dynamically ──
  function initSearchBar() {
    let searchContainer = document.getElementById('menuSearchContainer');
    if (!searchContainer) {
      searchContainer = document.createElement('div');
      searchContainer.id = 'menuSearchContainer';
      searchContainer.className = 'menu-search-container fade-in';
      searchContainer.innerHTML = `
        <div class="menu-search-wrapper">
          <svg class="menu-search-icon" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
          </svg>
          <input type="text" id="menuSearchInput" placeholder="Buscar productos o servicios..." aria-label="Buscar en el catálogo">
        </div>
        <div class="menu-search-suggestions">
          <span class="suggestion-title">Sugerido:</span>
          <span class="suggestion-tag" onclick="window.fillSearch('Arepa')">🫓 Arepa</span>
          <span class="suggestion-tag" onclick="window.fillSearch('Pan')">🥐 Pan</span>
          <span class="suggestion-tag" onclick="window.fillSearch('Paseo')">🐕 Paseo</span>
          <span class="suggestion-tag" onclick="window.fillSearch('Técnico')">🔧 Técnico</span>
        </div>
      `;
      // Insertar justo antes del grid de productos
      container.parentNode.insertBefore(searchContainer, container);
      
      const searchInput = document.getElementById('menuSearchInput');
      searchInput.addEventListener('input', () => {
        renderProducts(searchInput.value.toLowerCase().trim());
      });
    }
  }

  // Global helper for suggestions click
  window.fillSearch = function(text) {
    const searchInput = document.getElementById('menuSearchInput');
    if (searchInput) {
      searchInput.value = text;
      renderProducts(text.toLowerCase().trim());
      searchInput.focus();
    }
  };

  // ── Tab Rendering ──
  function renderTabs() {
    const tabsHTML = Object.entries(CATALOG).map(([key, biz]) => `
      <button class="menu-tab ${key === selectedBusiness ? 'active' : ''}" data-biz="${escapeHtml(key)}">
        <span class="tab-emoji-icon">${escapeHtml(biz.emoji)}</span>
        <span class="tab-text-content">
          <span class="tab-name-title">${escapeHtml(biz.name)}</span>
          <span class="tab-zone">${escapeHtml(biz.zone)}</span>
        </span>
      </button>
    `).join('');

    const tabsContainer = document.getElementById('menuTabs');
    tabsContainer.innerHTML = tabsHTML;

    tabsContainer.querySelectorAll('.menu-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        selectedBusiness = tab.dataset.biz;
        
        // Reset search bar on tab change
        const searchInput = document.getElementById('menuSearchInput');
        if (searchInput) {
          searchInput.value = '';
          const biz = CATALOG[selectedBusiness];
          searchInput.placeholder = `Buscar en ${biz.name}...`;
        }

        renderTabs();
        renderProducts();
      });
    });
  }

  // ── Product/Service Card Rendering ──
  function renderProducts(filterQuery = '') {
    const biz = CATALOG[selectedBusiness];
    if (!biz) return;

    container.className = 'product-grid';

    // Filter items based on query
    const filteredItems = biz.items.map((item, originalIndex) => ({ ...item, originalIndex }))
      .filter(item => {
        if (!filterQuery) return true;
        return item.name.toLowerCase().includes(filterQuery) || 
               (item.provider && item.provider.toLowerCase().includes(filterQuery));
      });

    if (filteredItems.length === 0) {
      container.innerHTML = `
        <div class="menu-no-results">
          <div class="no-results-icon">🔍</div>
          <p class="no-results-msg">No encontramos productos o servicios que coincidan con tu búsqueda.</p>
        </div>
      `;
      return;
    }

    container.innerHTML = filteredItems.map((item) => {
      const isService = isServiceType(item.type);
      const originalIndex = item.originalIndex;

      // Deterministic rating based on item name hash
      let hash = 0;
      for (let charIndex = 0; charIndex < item.name.length; charIndex++) {
        hash = item.name.charCodeAt(charIndex) + ((hash << 5) - hash);
      }
      const score = (4.7 + Math.abs(hash % 3) * 0.1).toFixed(1);
      const reviewsCount = 12 + Math.abs(hash % 85);
      
      // Estimate wait/delivery time
      const waitTime = isService ? 'Disponible hoy' : `${15 + Math.abs(hash % 3) * 5}-${25 + Math.abs(hash % 3) * 5} min`;
      const deliveryFee = window.DELIVERY_FEE || 2500;
      const deliveryFeeLabel = isService ? 'Respuesta rápida' : `Envío $${deliveryFee.toLocaleString('es-CO')}`;

      // Choose a premium tag based on item category and hash
      let badgeHTML = '';
      if (isService) {
        const serviceBadges = ['Express', 'Destacado', 'Recomendado', 'Verificado'];
        const badgeText = serviceBadges[Math.abs(hash) % serviceBadges.length];
        badgeHTML = `<span class="prod-badge prod-badge--service">${badgeText}</span>`;
      } else {
        const productBadges = ['Más vendido', 'Casero', 'Popular', 'Fresco'];
        const badgeText = productBadges[Math.abs(hash) % productBadges.length];
        if (Math.abs(hash) % 2 === 0) {
          badgeHTML = `<span class="prod-badge prod-badge--product">${badgeText}</span>`;
        }
      }

      return `
        <div class="product-card ${isService ? 'product-card--service' : ''}">
          <div class="product-media-wrapper">
            <div class="product-emoji-backdrop">
              <span class="product-emoji-3d">${escapeHtml(item.emoji)}</span>
            </div>
            ${badgeHTML}
          </div>
          <div class="product-info">
            <span class="product-merchant-tag">🏪 ${escapeHtml(biz.name)}</span>
            <div class="product-rating">
              <span class="stars-icon">⭐</span> ${score} <span class="reviews-count">(${reviewsCount})</span>
            </div>
            <h4 class="product-name">${escapeHtml(item.name)}</h4>
            
            <div class="product-meta-row">
              <span class="product-delivery-time">${isService ? '⚡' : '🛵'} ${waitTime}</span>
              <span class="product-meta-divider"></span>
              <span class="product-delivery-fee">${deliveryFeeLabel}</span>
            </div>

            ${isService && item.provider ? `<p class="product-meta-detail">👤 <strong>Proveedor:</strong> ${escapeHtml(item.provider)}</p>` : ''}
            ${isService && item.duration ? `<p class="product-meta-detail">⏱️ <strong>Duración:</strong> ${escapeHtml(item.duration)}</p>` : ''}
            ${item.zone ? `<p class="product-meta-detail">📍 <strong>Zona:</strong> ${escapeHtml(item.zone)}</p>` : ''}
            <p class="product-price">${formatPrice(item.price)}${isService ? '/servicio' : ''}</p>
          </div>
          <button class="add-to-cart-btn" id="addBtn_${escapeHtml(selectedBusiness)}_${originalIndex}"
            onclick="addProductToCart('${escapeHtml(selectedBusiness)}', ${originalIndex}, this)">
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
            </svg>
            ${isService ? 'Reservar' : 'Agregar'}
          </button>
        </div>
      `;
    }).join('');

    // Trigger GSAP stagger animation on newly loaded cards
    if (typeof gsap !== 'undefined') {
      gsap.fromTo(container.querySelectorAll('.product-card'),
        { opacity: 0, y: 30, scale: 0.95 },
        { 
          opacity: 1, 
          y: 0, 
          scale: 1, 
          duration: 0.4, 
          stagger: 0.04, 
          ease: "power2.out", 
          clearProps: "transform,opacity",
          onComplete: initTiltEffects
        }
      );
    } else {
      // Fallback: set opacity to 1 instantly
      container.querySelectorAll('.product-card').forEach(card => card.style.opacity = '1');
      initTiltEffects();
    }
  }

  // ── 3D Hover Tilt Effect Helper ──
  function initTiltEffects() {
    // Only run if device supports hover interactions (desktop mice)
    if (window.matchMedia('(hover: none)').matches) return;

    const cards = document.querySelectorAll('.product-card');
    cards.forEach(card => {
      card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        const centerX = rect.width / 2;
        const centerY = rect.height / 2;
        
        // Max tilt of 6 degrees
        const rotateX = ((centerY - y) / centerY) * 6;
        const rotateY = ((x - centerX) / centerX) * 6;
        
        card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-8px) scale(1.02)`;
        card.style.transition = 'transform 0.1s ease, box-shadow 0.3s ease, border-color 0.3s ease';
      });

      card.addEventListener('mouseleave', () => {
        card.style.transform = 'perspective(1000px) rotateX(0deg) rotateY(0deg) translateY(0) scale(1)';
        card.style.transition = 'transform 0.4s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.4s, border-color 0.4s';
      });
    });
  }

  // ── Fly-to-Cart Arc Animation Helper ──
  window.animateFlyToCart = function(startEl, emoji) {
    const cartFab = document.getElementById('cartFab');
    if (!cartFab || typeof gsap === 'undefined') return;

    const startRect = startEl.getBoundingClientRect();
    const cartRect = cartFab.getBoundingClientRect();

    const flyer = document.createElement('div');
    flyer.className = 'flyer-emoji';
    flyer.textContent = emoji;
    flyer.style.position = 'fixed';
    flyer.style.left = `${startRect.left + startRect.width/2}px`;
    flyer.style.top = `${startRect.top + startRect.height/2}px`;
    flyer.style.zIndex = '10000';
    flyer.style.pointerEvents = 'none';
    flyer.style.fontSize = '2.5rem';
    flyer.style.transform = 'translate(-50%, -50%)';
    document.body.appendChild(flyer);

    // Target coordinates relative to viewport
    const targetX = cartRect.left + cartRect.width/2;
    const targetY = cartRect.top + cartRect.height/2;

    // Sparkle trail generators
    for (let j = 0; j < 8; j++) {
      setTimeout(() => {
        const flyerRect = flyer.getBoundingClientRect();
        if (!flyerRect.top) return; // If already removed
        
        const sparkle = document.createElement('span');
        sparkle.textContent = '✨';
        sparkle.style.position = 'fixed';
        sparkle.style.left = `${flyerRect.left + 15 + (Math.random() - 0.5) * 15}px`;
        sparkle.style.top = `${flyerRect.top + 15 + (Math.random() - 0.5) * 15}px`;
        sparkle.style.fontSize = '1.2rem';
        sparkle.style.pointerEvents = 'none';
        sparkle.style.zIndex = '9999';
        sparkle.style.opacity = '1';
        document.body.appendChild(sparkle);
        
        gsap.to(sparkle, {
          y: '+=20',
          opacity: 0,
          scale: 0.5,
          duration: 0.5,
          ease: 'power1.out',
          onComplete: () => sparkle.remove()
        });
      }, j * 90);
    }

    // Fly animation with arc
    gsap.to(flyer, {
      x: targetX - (startRect.left + startRect.width/2),
      y: targetY - (startRect.top + startRect.height/2),
      scale: 0.3,
      opacity: 0.7,
      rotation: 360,
      duration: 0.8,
      ease: "power2.inOut",
      onComplete: () => {
        flyer.remove();
        // Pulse animation on the cart FAB
        gsap.fromTo(cartFab, 
          { scale: 1 }, 
          { scale: 1.25, duration: 0.15, yoyo: true, repeat: 1, ease: "back.out(2)" }
        );
      }
    });
  };

  // ── Global Add Handler ──
  window.addProductToCart = function(bizKey, itemIndex, btnEl) {
    const biz = CATALOG[bizKey];
    const item = biz.items[itemIndex];
    if (!item || !window.cartUI) return;

    const isService = isServiceType(item.type);

    if (isService) {
      window.cartUI.addService(item, biz.name);
    } else {
      window.cartUI.addProduct(item, biz.name);
    }

    // Trigger Fly-to-Cart animation
    const cardEl = btnEl.closest('.product-card');
    const emojiEl = cardEl ? cardEl.querySelector('.product-emoji-3d') : null;
    if (emojiEl) {
      window.animateFlyToCart(emojiEl, item.emoji);
    } else {
      window.animateFlyToCart(btnEl, item.emoji);
    }

    const originalHTML = btnEl.innerHTML;
    btnEl.classList.add('added');
    btnEl.innerHTML = `
      <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="20 6 9 17 4 12"/>
      </svg>
      ${isService ? '¡Reservado!' : '¡Agregado!'}
    `;

    setTimeout(() => {
      btnEl.classList.remove('added');
      btnEl.innerHTML = originalHTML;
    }, 1200);
  };

  loadCatalog();

  // Listen for hash changes
  window.addEventListener('hashchange', () => {
    selectedBusiness = getInitialCategory();
    
    // Reset search bar input on hash/category change
    const searchInput = document.getElementById('menuSearchInput');
    if (searchInput) {
      searchInput.value = '';
    }

    renderTabs();
    renderProducts();
  });
});
