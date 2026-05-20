import re

def update_index():
    with open('index.html', 'r', encoding='utf-8') as f:
        html = f.read()

    # 1. Swiper CSS and JS CDN
    html = html.replace('<link rel="stylesheet" href="css/landing-revamp.css">', 
                        '<link rel="stylesheet" href="css/landing-revamp.css">\n  <!-- Swiper CSS -->\n  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.css" />')
    html = html.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>',
                        '<!-- Swiper JS -->\n  <script src="https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.js"></script>\n  <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.2/gsap.min.js"></script>')

    # 2. Add BG Blobs and Custom Cursor after <body>
    html = html.replace('<body>', 
                        '<body>\n\n  <!-- Custom Cursor -->\n  <div class="cursor-dot"></div>\n  <div class="cursor-ring"></div>\n\n  <!-- Background Decorative Blobs -->\n  <div class="bg-blobs">\n    <div class="blob blob-1"></div>\n    <div class="blob blob-2"></div>\n    <div class="blob blob-3"></div>\n  </div>')

    # 3. Fix Services Horizontal Scroll (if it exists)
    html = html.replace('<div class="horizontal-scroll-container">\n        <div class="horizontal-scroll-track services-showcase">', 
                        '<div class="services-showcase">')

    # 4. Replace Avatar emojis with images
    html = html.replace('<div class="testi-avatar" style="background: linear-gradient(135deg, #FF6F00, #FF9800);">👩‍💼</div>',
                        '<div class="testi-avatar"><img src="assets/avatar-maria.png" alt="María" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>')
    html = html.replace('<div class="testi-avatar" style="background: linear-gradient(135deg, #00C853, #69F0AE);">👨‍💻</div>',
                        '<div class="testi-avatar"><img src="assets/avatar-josue.png" alt="Josué" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>')
    html = html.replace('<div class="testi-avatar" style="background: linear-gradient(135deg, #3B82F6, #60A5FA);">🏢</div>',
                        '<div class="testi-avatar"><img src="assets/avatar-3minutos.png" alt="3 Minutos" style="width:100%;height:100%;object-fit:cover;border-radius:50%;"></div>')

    # 5. Convert Business Section to Swiper & replace images
    bento_original = """<div class="business-bento fade-in">
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-domicilios.png" alt="Sin comisiones abusivas" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>💰 Sin comisiones abusivas</h4>
            <p>Modelo justo con suscripción mensual asequible, no un porcentaje de cada venta.</p>
          </div>
        </div>
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-panel.png" alt="Panel de gestión" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>📊 Panel de gestión de pedidos</h4>
            <p>Controla tus pedidos, horarios y menú desde una herramienta fácil de usar.</p>
          </div>
        </div>
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-comunidad.png" alt="Clientes de tu barrio" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>📍 Clientes de tu mismo barrio</h4>
            <p>Personas que ya te conocen y confían en ti. Refuerza la relación con tu comunidad.</p>
          </div>
        </div>
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-mascotas.png" alt="Fácil de usar" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>📱 Fácil de usar, sin conocimientos técnicos</h4>
            <p>Interfaz sencilla pensada para que cualquier persona pueda gestionar su negocio.</p>
          </div>
        </div>
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-mandados.png" alt="Más visibilidad local" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>📈 Más visibilidad local</h4>
            <p>Aparece en la app y en WhatsApp para todos los vecinos que buscan servicios cerca.</p>
          </div>
        </div>
        <div class="bento-card">
          <div class="bento-card-img"><img src="assets/img-tecnicos.png" alt="Profesionales del barrio" loading="lazy"></div>
          <div class="bento-card-body">
            <h4>🔧 Profesionales del barrio</h4>
            <p>Ofrece tus servicios técnicos o tutorías directamente a los vecinos que te necesitan.</p>
          </div>
        </div>
      </div>"""

    swiper_replacement = """<div class="swiper business-swiper fade-in">
        <div class="swiper-wrapper">
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-1.jpg" alt="Sin comisiones abusivas" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>💰 Sin comisiones abusivas</h4>
              <p>Modelo justo con suscripción mensual asequible, no un porcentaje de cada venta.</p>
            </div>
          </div>
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-2.jpg" alt="Panel de gestión" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>📊 Panel de gestión de pedidos</h4>
              <p>Controla tus pedidos, horarios y menú desde una herramienta fácil de usar.</p>
            </div>
          </div>
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-3.jpg" alt="Clientes de tu barrio" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>📍 Clientes de tu mismo barrio</h4>
              <p>Personas que ya te conocen y confían en ti. Refuerza la relación con tu comunidad.</p>
            </div>
          </div>
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-4.jpg" alt="Fácil de usar" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>📱 Fácil de usar, sin conocimientos técnicos</h4>
              <p>Interfaz sencilla pensada para que cualquier persona pueda gestionar su negocio.</p>
            </div>
          </div>
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-5.jpg" alt="Más visibilidad local" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>📈 Más visibilidad local</h4>
              <p>Aparece en la app y en WhatsApp para todos los vecinos que buscan servicios cerca.</p>
            </div>
          </div>
          <div class="swiper-slide bento-card">
            <div class="bento-card-img"><img src="assets/negocio-6.jpg" alt="Profesionales del barrio" loading="lazy"></div>
            <div class="bento-card-body">
              <h4>🔧 Profesionales del barrio</h4>
              <p>Ofrece tus servicios técnicos o tutorías directamente a los vecinos que te necesitan.</p>
            </div>
          </div>
        </div>
        <!-- Swiper Pagination -->
        <div class="swiper-pagination"></div>
        <!-- Swiper Navigation -->
        <div class="swiper-button-prev"></div>
        <div class="swiper-button-next"></div>
      </div>"""
    
    html = html.replace(bento_original, swiper_replacement)

    # 6. Bump cache version to v=37
    html = html.replace('js/gsap-animations.js?v=34', 'js/gsap-animations.js?v=37')
    html = html.replace('js/gsap-animations.js?v=35', 'js/gsap-animations.js?v=37')
    html = html.replace('js/gsap-animations.js?v=36', 'js/gsap-animations.js?v=37')

    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html)
        print("Updated index.html successfully")

if __name__ == '__main__':
    update_index()
