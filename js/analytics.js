/* ==========================================================
   BarrioYa — Analytics & Conversion Tracking (GA4 + Meta Pixel)
   Se activa automáticamente al configurar GA4_MEASUREMENT_ID o
   META_PIXEL_ID en js/config.js. Sin IDs, opera en modo no-op.
   ========================================================== */

(function () {
  const gaId = (window.GA4_MEASUREMENT_ID || '').trim();
  const pixelId = (window.META_PIXEL_ID || '').trim();

  if (gaId) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', gaId);

    const s = document.createElement('script');
    s.async = true;
    s.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(gaId)}`;
    document.head.appendChild(s);
  }

  if (pixelId) {
    !(function (f, b, e, v, n, t, s) {
      if (f.fbq) return;
      n = f.fbq = function () {
        n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments);
      };
      if (!f._fbq) f._fbq = n;
      n.push = n;
      n.loaded = true;
      n.version = '2.0';
      n.queue = [];
      t = b.createElement(e);
      t.async = true;
      t.src = v;
      s = b.getElementsByTagName(e)[0];
      s.parentNode.insertBefore(t, s);
    })(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
    window.fbq('init', pixelId);
    window.fbq('track', 'PageView');
  }

  const FB_EVENT_MAP = {
    add_to_cart: 'AddToCart',
    purchase: 'Purchase',
    bot_nearby_search: 'Search',
    bot_order_confirmed: 'Purchase',
    lead: 'Lead',
  };

  window.barrioyaTrack = function (eventName, params = {}) {
    try {
      if (typeof window.gtag === 'function' && gaId) {
        window.gtag('event', eventName, params);
      }
      if (typeof window.fbq === 'function' && pixelId) {
        const fbName = FB_EVENT_MAP[eventName] || eventName;
        window.fbq('track', fbName, params);
      }
    } catch (_) { /* ignore telemetry errors */ }
  };
})();
