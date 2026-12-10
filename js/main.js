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

  const prefersReduced =
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let alreadySeen = false;
  try {
    alreadySeen = sessionStorage.getItem('by_intro_seen') === '1';
  } catch {}

  if (alreadySeen || prefersReduced) {
    body.classList.remove('preloader-active');
    body.style.overflow = '';
    preloader.style.display = 'none';
    preloader.remove();
    return;
  }

  try {
    sessionStorage.setItem('by_intro_seen', '1');
  } catch {}

  body.classList.add('preloader-active');
  let dismissed = false;

  const fadeOutPreloader = () => {
    if (dismissed) return;
    dismissed = true;
    preloader.classList.add('fade-out');

    setTimeout(() => {
      preloader.style.display = 'none';
      body.classList.remove('preloader-active');
      body.style.overflow = '';
    }, 300);
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      setTimeout(fadeOutPreloader, 350);
    }, { once: true });
  } else {
    setTimeout(fadeOutPreloader, 350);
  }

  // Hard fallback so slow third-party resources never stall first paint
  setTimeout(fadeOutPreloader, 800);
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

      const API_BASE = window.API_BASE_URL || '';
      const bizName = (document.getElementById('businessName')?.value || '').trim();
      const bizType = (document.getElementById('businessType')?.value || '').trim();
      const contactName = (document.getElementById('contactName')?.value || '').trim();
      const phone = (document.getElementById('phone')?.value || '').trim();
      const neighborhood = (document.getElementById('neighborhood')?.value || '').trim();
      const waChoice = affiliationForm.querySelector('input[name="whatsappBusiness"]:checked')?.value === 'si';
      const message = (document.getElementById('message')?.value || '').trim();

      let submitted = false;
      try {
        const apiResp = await fetch(`${API_BASE}/api/afiliaciones`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            business_name: bizName,
            business_type: bizType,
            contact_name: contactName,
            phone,
            neighborhood,
            whatsapp_business: waChoice,
            message: message || null,
          }),
        });
        if (apiResp.ok) {
          submitted = true;
          if (typeof window.barrioyaTrack === 'function') {
            window.barrioyaTrack('affiliation_submitted', {
              business_type: bizType,
              neighborhood,
            });
          }
        }
      } catch (apiErr) {
        console.warn('[afiliaciones] API fallback:', apiErr);
      }

      if (submitted) {
        showSuccess();
        return;
      }

      // Fallback Formspree si el backend no estuviera disponible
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
            return;
          }
          const data = await response.json().catch(() => ({}));
          throw new Error(data.error || 'Error al enviar el formulario');
        } catch (error) {
          console.error('Formspree error:', error);
          alert('Hubo un problema al enviar tu solicitud. Por favor intenta de nuevo o contáctanos por WhatsApp.');
          submitBtn.disabled = false;
          submitBtn.innerHTML = originalBtnText;
          return;
        }
      }

      alert('No pudimos enviar tu solicitud en este momento. Escríbenos por WhatsApp para activarte de inmediato.');
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnText;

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
    const buyerAddress = document.getElementById('buyerAddress');
    const buyerNeighborhood = document.getElementById('buyerNeighborhood');
    if (buyerName) buyerName.value = '';
    if (buyerPhone) buyerPhone.value = '';
    if (buyerEmail) buyerEmail.value = '';
    if (buyerAddress) buyerAddress.value = '';
    if (buyerNeighborhood) buyerNeighborhood.value = '';

    // 3. Resetear selección de método de pago
    document.querySelectorAll('.payment-method').forEach(m => m.classList.remove('selected'));
    const defaultMethod = document.getElementById('methodNequi');
    if (defaultMethod) defaultMethod.classList.add('selected');
  };

  // Custom cursor has been modularized into js/custom-cursor.js

  // ══════════════════════════════════════════════════════════
  // PAGE TRANSITION — Smooth fade-out on internal navigation
  // ══════════════════════════════════════════════════════════
  document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href]');
    if (!link) return;

    const href = link.getAttribute('href');
    // Only handle local .html pages (not anchors, external URLs, or hashes)
    if (!href) return;
    if (href.startsWith('#') || href.startsWith('http') || href.startsWith('mailto') || href.startsWith('tel') || href.startsWith('javascript')) return;
    if (link.target === '_blank') return;

    // Only intercept if it's a local page navigation (.html file)
    if (href.includes('.html')) {
      e.preventDefault();
      document.body.classList.add('page-exit');
      setTimeout(() => {
        window.location.href = href;
      }, 300);
    }
  });

  // ══════════════════════════════════════════════════════════
  // LAZY VIDEO LOADER (Ahorro de datos 4G en móvil)
  // Carga bajo demanda en móvil/Save-Data al tocar; en desktop solo al entrar en viewport
  // ══════════════════════════════════════════════════════════
  const lazyVideos = document.querySelectorAll('video.lazy-video');
  if (lazyVideos.length > 0) {
    const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    const saveData = Boolean(conn && (conn.saveData || /2g/i.test(conn.effectiveType || '')));
    const isMobile = window.innerWidth < 768;

    const activateVideo = (video) => {
      const sources = video.querySelectorAll('source[data-src]');
      let changed = false;
      sources.forEach((srcEl) => {
        if (!srcEl.getAttribute('src')) {
          srcEl.setAttribute('src', srcEl.dataset.src);
          changed = true;
        }
      });
      if (changed) video.load();
      const p = video.play();
      if (p && typeof p.catch === 'function') p.catch(() => {});
    };

    if (saveData || isMobile) {
      lazyVideos.forEach((video) => {
        const tapTarget =
          video.closest('.service-video-wrap, .svc-detail-media') ||
          video.parentElement ||
          video;
        tapTarget.addEventListener(
          'click',
          () => {
            activateVideo(video);
          },
          { once: true }
        );
      });
    } else if ('IntersectionObserver' in window) {
      const videoObserver = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            const video = entry.target;
            if (entry.isIntersecting) {
              activateVideo(video);
            } else if (!video.paused) {
              video.pause();
            }
          });
        },
        { rootMargin: '40px 0px', threshold: 0.35 }
      );

      lazyVideos.forEach((v) => videoObserver.observe(v));
    }
  }

}; // end initApp

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}

