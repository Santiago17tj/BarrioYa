/* ==========================================================
   BarrioYa – Main JavaScript
   Interactividad: navbar, menú móvil, scroll, animaciones, form
   ========================================================== */

/* ═══════════════════════════════════════════════════════════
   PRELOADER INITIALIZATION – Splash Screen
   ═══════════════════════════════════════════════════════════ */

const initPreloader = () => {
  const preloader = document.getElementById('preloader');
  const body = document.body;

  if (!preloader) return;

  // Set body overflow hidden while preloader is active
  body.classList.add('preloader-active');

  // Function to fade out preloader
  const fadeOutPreloader = () => {
    preloader.classList.add('fade-out');
    
    // Remove preloader-active class and restore scroll after animation
    setTimeout(() => {
      body.classList.remove('preloader-active');
      body.style.overflow = '';
    }, 800); // Match transition duration
  };

  // Trigger preloader fade-out after page load (2.5 seconds)
  const preloaderDuration = 2500; // 2.5 seconds

  // If page is already loaded (cached)
  if (document.readyState === 'complete') {
    setTimeout(fadeOutPreloader, preloaderDuration);
  } else {
    // Wait for page load
    window.addEventListener('load', () => {
      setTimeout(fadeOutPreloader, preloaderDuration);
    }, { once: true });
  }
};

// Initialize preloader immediately
initPreloader();

/* ═══════════════════════════════════════════════════════════
   MAIN APP INITIALIZATION
   ═══════════════════════════════════════════════════════════ */

const initApp = () => {

  // ── Page Load Animation ── trigger fade-in
  requestAnimationFrame(() => {
    document.body.classList.add('page-loaded');
  });

  // ── Navbar Scroll Effect ──
  const navbar = document.getElementById('navbar');
  
  const handleNavbarScroll = () => {
    if (!navbar) return;
    if (window.scrollY > 50) {
      navbar.classList.add('scrolled');
    } else {
      navbar.classList.remove('scrolled');
    }
  };

  if (navbar) {
    window.addEventListener('scroll', handleNavbarScroll, { passive: true });
    handleNavbarScroll(); // Initial check
  }

  // ── Scroll Progress Bar ──
  const progressBar = document.getElementById('scrollProgressBar');
  const handleScrollProgress = () => {
    if (!progressBar) return;
    const totalHeight = document.documentElement.scrollHeight - window.innerHeight;
    if (totalHeight <= 0) return;
    const progress = (window.scrollY / totalHeight) * 100;
    progressBar.style.width = `${progress}%`;
  };
  window.addEventListener('scroll', handleScrollProgress, { passive: true });
  handleScrollProgress(); // Initial check


  // ── Mobile Menu Toggle ──
  const navbarToggle = document.getElementById('navbarToggle');
  const mobileMenu = document.getElementById('mobileMenu');

  if (navbarToggle && mobileMenu) {
    navbarToggle.addEventListener('click', () => {
      navbarToggle.classList.toggle('active');
      mobileMenu.classList.toggle('active');
      document.body.style.overflow = mobileMenu.classList.contains('active') ? 'hidden' : '';
    });

    // Close mobile menu when clicking a link
    const mobileLinks = mobileMenu.querySelectorAll('.mobile-link');
    mobileLinks.forEach(link => {
      link.addEventListener('click', () => {
        navbarToggle.classList.remove('active');
        mobileMenu.classList.remove('active');
        document.body.style.overflow = '';
      });
    });
  }

  // ── Smooth Scroll for Anchor Links ──
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
      const targetId = this.getAttribute('href');
      if (targetId === '#') return;
      
      const targetElement = document.querySelector(targetId);
      if (targetElement) {
        e.preventDefault();
        const navbarHeight = navbar ? navbar.offsetHeight : 0;
        const targetPosition = targetElement.getBoundingClientRect().top + window.pageYOffset - navbarHeight;
        
        window.scrollTo({
          top: targetPosition,
          behavior: 'smooth'
        });
      }
    });
  });

  // ── Scroll Animations (IntersectionObserver) ──
  const animatedElements = document.querySelectorAll('.fade-in, .fade-in-left, .fade-in-right, .animate-on-scroll, .reveal-3d, .reveal-scale, .reveal-fade-up');

  // Counter animation helper
  const animateCounter = (el) => {
    const target = parseFloat(el.dataset.target || '0');
    const suffix = el.dataset.suffix || '';
    const duration = 1600;
    const start = performance.now();
    const startVal = 0;
    const step = (now) => {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      const value = Math.floor(startVal + (target - startVal) * eased);
      el.textContent = value + suffix;
      if (t < 1) requestAnimationFrame(step);
      else el.textContent = target + suffix;
    };
    requestAnimationFrame(step);
  };

  if ('IntersectionObserver' in window) {
    const animationObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const delay = entry.target.dataset.delay || 0;
          setTimeout(() => {
            entry.target.classList.add('visible');
            // If this element contains counters, animate them
            const counters = entry.target.querySelectorAll('.counter');
            counters.forEach(c => animateCounter(c));
          }, delay);
          animationObserver.unobserve(entry.target);
        }
      });
    }, {
      threshold: 0.15,
      rootMargin: '0px 0px -40px 0px'
    });

    animatedElements.forEach((el) => {
      const parent = el.parentElement;
      if (parent) {
        const siblings = parent.querySelectorAll('.fade-in, .fade-in-left, .fade-in-right, .animate-on-scroll');
        if (siblings.length > 1) {
          const siblingIndex = Array.from(siblings).indexOf(el);
          el.dataset.delay = siblingIndex * 120;
        }
      }
      animationObserver.observe(el);
    });
  } else {
    animatedElements.forEach(el => el.classList.add('visible'));
    document.querySelectorAll('.counter').forEach(c => {
      c.textContent = (c.dataset.target || '0') + (c.dataset.suffix || '');
    });
  }

  // ── Active Navigation Link on Scroll ──
  const sections = document.querySelectorAll('section[id]');
  const navLinks = document.querySelectorAll('.navbar-links a');

  const updateActiveLink = () => {
    const scrollPos = window.scrollY + 100;

    sections.forEach(section => {
      const sectionTop = section.offsetTop;
      const sectionHeight = section.offsetHeight;
      const sectionId = section.getAttribute('id');

      if (scrollPos >= sectionTop && scrollPos < sectionTop + sectionHeight) {
        navLinks.forEach(link => {
          link.classList.remove('active');
          if (link.getAttribute('href') === `#${sectionId}`) {
            link.classList.add('active');
          }
        });
      }
    });
  };

  window.addEventListener('scroll', updateActiveLink, { passive: true });

  // ── Affiliation Form Handling ──
  const affiliationForm = document.getElementById('affiliationForm');
  const successModal = document.getElementById('successModal');
  const closeModalBtn = document.getElementById('closeModal');

  if (affiliationForm) {
    affiliationForm.addEventListener('submit', async (e) => {
      // 1. Prevenir el comportamiento por defecto Inmediatamente
      e.preventDefault();
      
      // 2. Ejecutar la validación nativa de forma segura
      if (!affiliationForm.checkValidity()) {
          // Muestra los globos de error nativos sin bloquear el JS
          affiliationForm.reportValidity(); 
          return; // Detenemos la ejecución si hay errores
      }

      const submitBtn = affiliationForm.querySelector('button[type="submit"]');
      const originalBtnText = submitBtn.innerHTML;
      
      // UI state: Loading
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<span class="spinner"></span> Enviando...';

      // If using Formspree
      const action = affiliationForm.getAttribute('action');
      if (action && action.includes('formspree')) {
        try {
          const formData = new FormData(affiliationForm);
          const response = await fetch(action, {
            method: 'POST',
            body: formData,
            headers: {
              'Accept': 'application/json'
            }
          });

          if (response.ok) {
            showSuccess();
          } else {
            const data = await response.json();
            throw new Error(data.error || 'Error al enviar el formulario');
          }
        } catch (error) {
          console.error('Formspree error:', error);
          alert('Hubo un problema al enviar tu solicitud. Por favor intenta de nuevo o contáctanos por WhatsApp.');
          submitBtn.disabled = false;
          submitBtn.innerHTML = originalBtnText;
        }
        return;
      }

      // Fallback: show success modal simulado
      setTimeout(() => {
          showSuccess();
      }, 1000);

      function showSuccess() {
        if (successModal) {
          successModal.classList.add('active');
          document.body.style.overflow = 'hidden';
          affiliationForm.reset();
          submitBtn.disabled = false;
          submitBtn.innerHTML = originalBtnText;
        }
      }
    });

    // Remove error on input
    affiliationForm.querySelectorAll('.form-input, .form-select, .form-textarea').forEach(field => {
      field.addEventListener('input', () => {
        field.classList.remove('error');
        const errorEl = field.parentElement.querySelector('.form-error');
        if (errorEl) errorEl.classList.remove('show');
      });
    });
  }

  // ── Modal Close (Success Modal) ──
  if (closeModalBtn && successModal) {
    closeModalBtn.addEventListener('click', () => {
      successModal.classList.remove('active');
      document.body.style.overflow = '';
    });

    successModal.addEventListener('click', (e) => {
      if (e.target === successModal) {
        successModal.classList.remove('active');
        document.body.style.overflow = '';
      }
    });
  }

  // ── Modal Handling (Universal) ──
  const waitlistModal = document.getElementById('waitlistModal');
  const closeWaitlistBtn = document.getElementById('closeWaitlist');

  // Open Waitlist
  document.querySelectorAll('.open-waitlist').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      if (waitlistModal) {
        waitlistModal.classList.add('active');
        document.body.style.overflow = 'hidden';
      }
    });
  });

  // Close Modals (Waitlist)
  if (closeWaitlistBtn && waitlistModal) {
    const closeWaitlist = () => {
      waitlistModal.classList.remove('active');
      document.body.style.overflow = '';
    };
    closeWaitlistBtn.addEventListener('click', closeWaitlist);
    waitlistModal.addEventListener('click', (e) => {
      if (e.target === waitlistModal) closeWaitlist();
    });
  }

  // ── Keyboard Accessibility ──
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      // Close mobile menu
      if (mobileMenu && mobileMenu.classList.contains('active')) {
        navbarToggle.classList.remove('active');
        mobileMenu.classList.remove('active');
        document.body.style.overflow = '';
      }
      // Close success modal
      if (successModal && successModal.classList.contains('active')) {
        successModal.classList.remove('active');
        document.body.style.overflow = '';
      }
      // Close waitlist modal
      if (waitlistModal && waitlistModal.classList.contains('active')) {
        waitlistModal.classList.remove('active');
        document.body.style.overflow = '';
      }
    }
  });

  // ── Parallax-like subtle effect on hero ──
  const heroImage = document.querySelector('.hero-image');
  if (heroImage && window.innerWidth > 768) {
    window.addEventListener('scroll', () => {
      const scrolled = window.scrollY;
      if (scrolled < window.innerHeight) {
        heroImage.style.transform = `translateY(${scrolled * 0.1}px)`;
      }
    }, { passive: true });
  }

  // ── Checkout Reset Function ──
  // Definida SIEMPRE (antes estaba dentro del if del parallax → no existía en mobile)
  window.limpiarCheckout = function() {
    // 1. Vaciar el carrito (localStorage y memoria)
    if (window.cartManager) {
      window.cartManager.clear();
    }

    // 2. Limpiar el formulario de pago
    const buyerName = document.getElementById('buyerName');
    const buyerPhone = document.getElementById('buyerPhone');
    const buyerEmail = document.getElementById('buyerEmail');
    if (buyerName) buyerName.value = '';
    if (buyerPhone) buyerPhone.value = '';
    if (buyerEmail) buyerEmail.value = '';

    // 3. Resetear selección de método de pago
    document.querySelectorAll('.payment-method').forEach(m => m.classList.remove('selected'));
    const defaultMethod = document.getElementById('methodNequi');
    if (defaultMethod) defaultMethod.classList.add('selected');
  };

  // ── CUSTOM CURSOR SYSTEM ──
  // Vanilla JS high-performance cursor tracking using requestAnimationFrame and lerp
  const initCustomCursor = () => {
    // Only run if device supports hover interactions (desktop mice)
    if (window.matchMedia('(hover: none)').matches) return;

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
      const clickable = el.closest('a, button, input, textarea, select, [data-magnetic], .product-card, .btn, .cart-item-btn, .payment-method, .navbar-logo');
      if (clickable) {
        cursorDot.classList.add('cursor-hover');
        cursorRing.classList.add('cursor-hover');
      }
    });

    document.body.addEventListener('mouseout', (e) => {
      const el = e.target;
      if (!el) return;
      const clickable = el.closest('a, button, input, textarea, select, [data-magnetic], .product-card, .btn, .cart-item-btn, .payment-method, .navbar-logo');
      if (clickable) {
        cursorDot.classList.remove('cursor-hover');
        cursorRing.classList.remove('cursor-hover');
      }
    });
  };

  initCustomCursor();
}; // end initApp

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}

