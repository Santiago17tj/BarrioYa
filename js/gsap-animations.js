/* ==========================================================
   BarrioYa – Premium Animation Engine (Skill-Pack Edition)
   Adapted from 3d-scroll-website skill: RAF throttling,
   passive listeners, direct DOM updates, Lenis smooth scroll.
   ========================================================== */

(function () {
  'use strict';

  // ── Wait for DOM ──
  document.addEventListener('DOMContentLoaded', init);

  function init() {
    // 1. Check dependencies — fail gracefully
    const hasGSAP = typeof gsap !== 'undefined';
    const hasST = typeof ScrollTrigger !== 'undefined';

    if (!hasGSAP) {
      console.warn('[BarrioYa] GSAP not loaded — animations disabled.');
      showAllContent();
      return;
    }
    if (hasST) gsap.registerPlugin(ScrollTrigger);

    // 2. Lenis smooth scroll (Safari-safe config from skill)
    initLenis();

    // 3. Preloader (original SVG barrio animation — managed by inline script)
    //    We do NOT touch the preloader here; it runs from the inline <script>.
    //    We just wait for it to finish before starting scroll animations.
    const preloaderDelay = 3.5; // seconds — matches inline preloader duration

    // 4. Animate hero content after preloader
    gsap.delayedCall(preloaderDelay, function () {
      animateHero();
      if (hasST) {
        animateScrollSections();
        animateServiceCards();
        animateTestimonials();
        refreshTriggers();
      }
    });

    // 5. Magnetic buttons (runs immediately, no scroll needed)
    initMagneticButtons();

    // 6. Custom Cursor
    initCustomCursor();
  }

  // ═══════════════════════════════════════════════════════════
  // LENIS SMOOTH SCROLL
  // From skill ref: Safari wants higher lerp, no syncTouch
  // ═══════════════════════════════════════════════════════════
  function initLenis() {
    if (typeof Lenis === 'undefined') return;

    try {
      const lenis = new Lenis({
        duration: 1.2,
        easing: function (t) {
          return Math.min(1, 1.001 - Math.pow(2, -10 * t));
        },
        smooth: true,
        smoothTouch: false, // Safari-safe
      });

      // RAF loop — single ticking pattern (skill ref 06)
      function raf(time) {
        lenis.raf(time);
        requestAnimationFrame(raf);
      }
      requestAnimationFrame(raf);

      // Connect to ScrollTrigger
      if (typeof ScrollTrigger !== 'undefined') {
        lenis.on('scroll', ScrollTrigger.update);
        gsap.ticker.add(function (time) {
          lenis.raf(time * 1000);
        });
        gsap.ticker.lagSmoothing(0);
      }

      window.__barrioyaLenis = lenis;
    } catch (e) {
      console.warn('[BarrioYa] Lenis init failed:', e.message);
    }
  }

  // ═══════════════════════════════════════════════════════════
  // HERO ANIMATIONS
  // Stagger pattern from skill ref 02: spring-like ease, stagger 0.1
  // ═══════════════════════════════════════════════════════════
  function animateHero() {
    var heroContent = document.querySelector('.hero-content');
    if (!heroContent) return;

    // Animate children with stagger (badge → h1 → p → buttons → mockup)
    var elements = heroContent.querySelectorAll(
      '.hero-badge, h1, .hero-description, .hero-ctas, .hero-trust'
    );

    if (elements.length === 0) return;

    gsap.fromTo(
      elements,
      { y: 30, opacity: 0 },
      {
        y: 0,
        opacity: 1,
        duration: 0.8,
        stagger: 0.12,
        ease: 'power2.out',
        clearProps: 'transform,opacity',
      }
    );

    // Mockup wrapper (separate, slightly delayed)
    var mockup = document.querySelector('.hero-mockup-wrapper');
    if (mockup) {
      gsap.fromTo(
        mockup,
        { y: 40, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 1,
          ease: 'power2.out',
          delay: 0.5,
          clearProps: 'transform,opacity',
        }
      );
    }
  }

  // ═══════════════════════════════════════════════════════════
  // SCROLL-TRIGGERED SECTION REVEALS
  // Pattern from skill ref 02: AnimatedSection + AnimatedItem
  // Using GSAP ScrollTrigger instead of Framer Motion whileInView
  // ═══════════════════════════════════════════════════════════
  function animateScrollSections() {
    // Target all elements with .animate-on-scroll or .fade-in class
    var targets = document.querySelectorAll(
      '.animate-on-scroll, .fade-in, .section-title, .section-subtitle'
    );

    targets.forEach(function (el) {
      // Skip hero elements (already animated above)
      if (el.closest('.hero-content') || el.closest('.hero')) return;
      // Skip elements inside horizontal scroll (handled separately)
      if (el.closest('.horizontal-scroll-track')) return;

      gsap.fromTo(
        el,
        { y: 30, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.8,
          ease: 'power2.out',
          clearProps: 'transform,opacity',
          scrollTrigger: {
            trigger: el,
            start: 'top 88%',
            once: true,
          },
        }
      );
    });

    // Step cards, impact items, etc. — stagger within their parent
    var staggerGroups = [
      { parent: '.steps-grid', children: '.step-card' },
      { parent: '.impact-grid', children: '.impact-item' },
      { parent: '.historias-grid', children: '.historia-card' },
    ];

    staggerGroups.forEach(function (group) {
      var parent = document.querySelector(group.parent);
      if (!parent) return;

      var children = parent.querySelectorAll(group.children);
      if (children.length === 0) return;

      gsap.fromTo(
        children,
        { y: 40, opacity: 0 },
        {
          y: 0,
          opacity: 1,
          duration: 0.8,
          stagger: 0.15,
          ease: 'power2.out',
          clearProps: 'transform,opacity',
          scrollTrigger: {
            trigger: parent,
            start: 'top 80%',
            once: true,
          },
        }
      );
    });
  }

  // ═══════════════════════════════════════════════════════════
  // SERVICE CARDS — IMAGE REVEAL WITH CLIP-PATH
  // Pattern from skill ref 02: clip-path inset reveal
  // ═══════════════════════════════════════════════════════════
  function animateServiceCards() {
    var cards = document.querySelectorAll('.service-hero-card');

    cards.forEach(function (card) {
      var media = card.querySelector('.service-hero-media');
      if (!media) return;

      // Image/video reveal with clip-path
      gsap.fromTo(
        media,
        { clipPath: 'inset(0 0 100% 0)' },
        {
          clipPath: 'inset(0 0 0% 0)',
          duration: 1.2,
          ease: 'power3.inOut',
          scrollTrigger: {
            trigger: card,
            start: 'top 85%',
            once: true,
          },
        }
      );

      // Content fade up
      var content = card.querySelector('.service-hero-content');
      if (content) {
        gsap.fromTo(
          content,
          { y: 20, opacity: 0 },
          {
            y: 0,
            opacity: 1,
            duration: 0.8,
            ease: 'power2.out',
            delay: 0.3,
            clearProps: 'transform,opacity',
            scrollTrigger: {
              trigger: card,
              start: 'top 85%',
              once: true,
            },
          }
        );
      }
    });
  }

  // ═══════════════════════════════════════════════════════════
  // TESTIMONIALS ANIMATIONS
  // Stagger scale & fade in with elastic ease
  // ═══════════════════════════════════════════════════════════
  function animateTestimonials() {
    var showcase = document.querySelector('.testimonials-showcase');
    if (!showcase) return;

    var cards = showcase.querySelectorAll('.testi-card');
    if (cards.length === 0) return;

    gsap.fromTo(
      cards,
      { y: 50, opacity: 0, scale: 0.93 },
      {
        y: 0,
        opacity: 1,
        scale: 1,
        duration: 0.9,
        stagger: 0.18,
        ease: 'back.out(1.2)',
        clearProps: 'transform,opacity,scale',
        scrollTrigger: {
          trigger: showcase,
          start: 'top 85%',
          once: true,
        },
      }
    );
  }

  // ═══════════════════════════════════════════════════════════
  // MAGNETIC BUTTONS
  // Direct DOM via refs pattern (skill ref 06, section 2)
  // ═══════════════════════════════════════════════════════════
  function initMagneticButtons() {
    var magnets = document.querySelectorAll('[data-magnetic]');
    if (magnets.length === 0 || typeof gsap === 'undefined') return;

    magnets.forEach(function (btn) {
      btn.addEventListener(
        'mousemove',
        function (e) {
          var rect = btn.getBoundingClientRect();
          var x = (e.clientX - rect.left - rect.width / 2) * 0.3;
          var y = (e.clientY - rect.top - rect.height / 2) * 0.3;
          gsap.to(btn, { x: x, y: y, duration: 0.3, ease: 'power2.out' });
        },
        { passive: true }
      );

      btn.addEventListener('mouseleave', function () {
        gsap.to(btn, {
          x: 0,
          y: 0,
          duration: 0.5,
          ease: 'elastic.out(1, 0.3)',
        });
      });
    });
  }

  // ═══════════════════════════════════════════════════════════
  // SAFETY NET — ensure all content is visible if JS fails
  // ═══════════════════════════════════════════════════════════
  function showAllContent() {
    var hidden = document.querySelectorAll(
      '.animate-on-scroll, .fade-in, .section-title, .section-subtitle, .service-hero-card, .step-card, .impact-item'
    );
    hidden.forEach(function (el) {
      el.style.opacity = '1';
      el.style.transform = 'none';
    });
  }

  // ═══════════════════════════════════════════════════════════
  // REFRESH TRIGGERS
  // From skill ref: refresh after layout settles
  // ═══════════════════════════════════════════════════════════
  function refreshTriggers() {
    window.addEventListener('load', function () {
      ScrollTrigger.refresh();
    });
    // Safety refresh in case load already fired
    setTimeout(function () {
      ScrollTrigger.refresh();
    }, 2000);
  }

  // ═══════════════════════════════════════════════════════════
  // CUSTOM CURSOR
  // High performance cursor tracking using GSAP quickTo
  // ═══════════════════════════════════════════════════════════
  function initCustomCursor() {
    var cursorDot = document.querySelector('.cursor-dot');
    var cursorRing = document.querySelector('.cursor-ring');
    
    // Only initialize if elements exist and device has a fine pointer (mouse)
    if (!cursorDot || !cursorRing || window.matchMedia('(hover: none)').matches) return;

    // Use GSAP quickTo for highly optimized mouse tracking (60fps+)
    var xDot = gsap.quickTo(cursorDot, "left", {duration: 0.1, ease: "power3"});
    var yDot = gsap.quickTo(cursorDot, "top", {duration: 0.1, ease: "power3"});
    
    var xRing = gsap.quickTo(cursorRing, "left", {duration: 0.3, ease: "power3"});
    var yRing = gsap.quickTo(cursorRing, "top", {duration: 0.3, ease: "power3"});

    window.addEventListener('mousemove', function(e) {
      xDot(e.clientX);
      yDot(e.clientY);
      xRing(e.clientX);
      yRing(e.clientY);
    });

    // Add hover effect for clickable elements
    var clickables = document.querySelectorAll('a, button, input, textarea, select, [data-magnetic]');
    
    clickables.forEach(function(el) {
      el.addEventListener('mouseenter', function() {
        cursorDot.classList.add('cursor-hover');
        cursorRing.classList.add('cursor-hover');
      });
      el.addEventListener('mouseleave', function() {
        cursorDot.classList.remove('cursor-hover');
        cursorRing.classList.remove('cursor-hover');
      });
    });
  }
})();

  // -----------------------------------------------------------
  // SWIPER CAROUSEL (Business Section)
  // -----------------------------------------------------------
  function initSwiper() {
    if (typeof Swiper !== 'undefined' && document.querySelector('.business-swiper')) {
      new Swiper('.business-swiper', {
        slidesPerView: 1,
        spaceBetween: 20,
        loop: false, // Turned off loop to prevent cloning empty slides
        rewind: true, // Rewinds to start when hitting the end
        observer: true,
        observeParents: true,
        autoplay: {
          delay: 3500,
          disableOnInteraction: false,
        },
        pagination: {
          el: '.swiper-pagination',
          clickable: true,
        },
        navigation: {
          nextEl: '.swiper-button-next',
          prevEl: '.swiper-button-prev',
        },
        breakpoints: {
          640: {
            slidesPerView: 2,
            spaceBetween: 20,
          },
          1024: {
            slidesPerView: 3,
            spaceBetween: 30,
          }
        }
      });
    }
  }

  // Execute immediately if DOM is ready, otherwise wait for load
  if (document.readyState === 'complete' || document.readyState === 'interactive') {
    setTimeout(initSwiper, 100);
  } else {
    window.addEventListener('DOMContentLoaded', initSwiper);
    window.addEventListener('load', initSwiper);
  }


