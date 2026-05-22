/* ==========================================================
   BarrioYa – Unified High-Performance Custom Cursor Engine
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {
  // Only run if device supports hover interactions (desktop mice)
  if (window.matchMedia('(hover: none)').matches) return;

  // Dynamically inject cursor CSS styles if not already present
  if (!document.getElementById('custom-cursor-styles')) {
    const style = document.createElement('style');
    style.id = 'custom-cursor-styles';
    style.textContent = `
      .cursor-dot {
        position: fixed;
        top: 0; left: 0;
        width: 8px; height: 8px;
        background: #00C853;
        border-radius: 50%;
        pointer-events: none;
        z-index: 999999;
        transform: translate(-50%, -50%);
        transition: width 0.3s, height 0.3s, background 0.3s;
        mix-blend-mode: difference;
        opacity: 0;
      }
      .cursor-ring {
        position: fixed;
        top: 0; left: 0;
        width: 36px; height: 36px;
        border: 2px solid #00C853;
        border-radius: 50%;
        pointer-events: none;
        z-index: 999998;
        transform: translate(-50%, -50%);
        transition: width 0.25s ease, height 0.25s ease, border-color 0.3s ease, opacity 0.3s ease;
        opacity: 0;
      }
      body.cursor-visible .cursor-dot {
        opacity: 1;
      }
      body.cursor-visible .cursor-ring {
        opacity: 0.5;
      }
      .cursor-dot.cursor-hover {
        width: 12px; height: 12px;
        background: #FFB400;
        mix-blend-mode: normal;
      }
      .cursor-ring.cursor-hover {
        width: 50px; height: 50px;
        border-color: #FFB400;
        opacity: 0.3;
      }
      .cursor-dot.cursor-clicking {
        width: 6px; height: 6px;
        background: #FFB400 !important;
      }
      .cursor-ring.cursor-clicking {
        width: 24px; height: 24px;
        border-color: #FFB400 !important;
        opacity: 0.8;
      }
      @media (hover: hover) and (pointer: fine) {
        body.has-custom-cursor,
        body.has-custom-cursor * {
          cursor: none !important;
        }
      }
      @media (hover: none) {
        .cursor-dot, .cursor-ring {
          display: none !important;
        }
      }
    `;
    document.head.appendChild(style);
  }

  let cursorDot = document.querySelector('.cursor-dot');
  let cursorRing = document.querySelector('.cursor-ring');

  // Create cursor elements dynamically if they do not exist
  if (!cursorDot) {
    cursorDot = document.createElement('div');
    cursorDot.className = 'cursor-dot';
    document.body.appendChild(cursorDot);
  }
  if (!cursorRing) {
    cursorRing = document.createElement('div');
    cursorRing.className = 'cursor-ring';
    document.body.appendChild(cursorRing);
  }

  // Set class to hide default system pointer
  document.body.classList.add('has-custom-cursor');

  // Start coordinates offscreen so it doesn't flash on load
  let mouseX = -100, mouseY = -100;
  let dotX = -100, dotY = -100;
  let ringX = -100, ringY = -100;
  let hasMoved = false;

  // Fast mousemove tracking
  window.addEventListener('mousemove', (e) => {
    mouseX = e.clientX;
    mouseY = e.clientY;
    
    if (!hasMoved) {
      hasMoved = true;
      // Snap immediately to mouse on first move
      dotX = mouseX;
      dotY = mouseY;
      ringX = mouseX;
      ringY = mouseY;
      document.body.classList.add('cursor-visible');
    }
  }, { passive: true });

  // Hide custom cursor when mouse leaves window
  document.addEventListener('mouseleave', () => {
    document.body.classList.remove('cursor-visible');
    hasMoved = false;
    mouseX = -100;
    mouseY = -100;
  });

  // Tactile click states
  window.addEventListener('mousedown', () => {
    cursorDot.classList.add('cursor-clicking');
    cursorRing.classList.add('cursor-clicking');
  });

  window.addEventListener('mouseup', () => {
    cursorDot.classList.remove('cursor-clicking');
    cursorRing.classList.remove('cursor-clicking');
  });

  const tick = () => {
    if (hasMoved) {
      // High performance Linear Interpolation (lerp)
      dotX += (mouseX - dotX) * 0.25;
      dotY += (mouseY - dotY) * 0.25;
      ringX += (mouseX - ringX) * 0.12;
      ringY += (mouseY - ringY) * 0.12;

      cursorDot.style.left = `${dotX}px`;
      cursorDot.style.top = `${dotY}px`;
      cursorRing.style.left = `${ringX}px`;
      cursorRing.style.top = `${ringY}px`;
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);

  // Event delegation for cursor hover states (very lightweight)
  document.body.addEventListener('mouseover', (e) => {
    const el = e.target;
    if (!el) return;
    const clickable = el.closest('a, button, input, textarea, select, [data-magnetic], .product-card, .btn, .cart-item-btn, .payment-method, .navbar-logo, .menu-tab');
    if (clickable) {
      cursorDot.classList.add('cursor-hover');
      cursorRing.classList.add('cursor-hover');
    }
  });

  document.body.addEventListener('mouseout', (e) => {
    const el = e.target;
    if (!el) return;
    const clickable = el.closest('a, button, input, textarea, select, [data-magnetic], .product-card, .btn, .cart-item-btn, .payment-method, .navbar-logo, .menu-tab');
    if (clickable) {
      cursorDot.classList.remove('cursor-hover');
      cursorRing.classList.remove('cursor-hover');
    }
  });
});
