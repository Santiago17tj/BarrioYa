import re
import os

def update_html():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Remove descriptions and tags from all service cards
    # Pattern to match <p>...</p> inside service-hero-content
    content = re.sub(r'<p>Panaderías, tiendas, restaurantes y todo tu barrio directo a tu puerta.</p>\s*<div class="service-hero-tags">.*?</div>', '', content, flags=re.DOTALL)
    content = re.sub(r'<p>Paseo, cuidado y baño para tu peludo con cuidadores verificados de tu zona.</p>\s*<div class="service-hero-tags">.*?</div>', '', content, flags=re.DOTALL)
    content = re.sub(r'<p>Pagos, diligencias, filas y vueltas locales. Nosotros vamos por ti.</p>\s*<div class="service-hero-tags">.*?</div>', '', content, flags=re.DOTALL)
    content = re.sub(r'<p>Plomeros, electricistas, refuerzo escolar y más del barrio.</p>\s*<div class="service-hero-tags">.*?</div>', '', content, flags=re.DOTALL)

    # 2. Add background to Cobertura section
    bg_cobertura = """
      <div class="bg-shapes-container">
        <div class="bg-glow bg-glow-1" style="background: #007aff; opacity: 0.15; top: 30%; right: -10%;"></div>
        <div class="bg-glow bg-glow-2" style="background: #00d46e; opacity: 0.15; bottom: -10%; left: -10%;"></div>
        <svg class="bg-shape" style="top: 15%; right: 15%; width: 100px; animation-delay: 1s;" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/></svg>
      </div>
"""
    if 'id="cobertura"' in content:
        content = re.sub(r'(<section[^>]*id="cobertura"[^>]*>)', r'\1\n' + bg_cobertura, content)

    # Bump version
    content = content.replace('v=47', 'v=48')

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("HTML updated: Removed text from cards and added Cobertura background.")

def update_css():
    css_path = 'css/landing-revamp.css'
    extra_css = """
/* ==========================================================
   UPDATES: Video Protagonism & Cobertura
   ========================================================== */

/* Make the video take up MORE space since we have less text */
.service-hero-media {
  height: 280px !important; /* Increased from 200px */
}

/* Make the text panel much smaller and compact */
.service-hero-content {
  padding: 15px 24px !important; /* Smaller padding */
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center; /* Center the text */
  text-align: center;
  margin: -30px 15px 15px 15px !important; /* Pull it slightly over the video */
  flex: none !important;
}

.service-hero-content h3 {
  margin: 5px 0 10px 0 !important;
  font-size: 1.5rem !important;
}

.service-hero-badge {
  margin-bottom: 5px !important;
}

.service-hero-cta {
  margin-top: 5px !important;
  font-weight: 700 !important;
}

/* Cobertura Section Upgrades */
.coverage-stats .stat-card {
  background: linear-gradient(145deg, #ffffff, #f8fafc) !important;
  border: 1px solid rgba(0,212,110,0.1) !important;
  box-shadow: 0 15px 35px rgba(0,0,0,0.04) !important;
  transition: all 0.4s ease !important;
  border-radius: 16px !important;
  position: relative;
  z-index: 1;
}

.coverage-stats .stat-card:hover {
  transform: translateY(-8px) scale(1.02) !important;
  box-shadow: 0 25px 50px rgba(0, 212, 110, 0.12) !important;
  border-color: rgba(0, 212, 110, 0.4) !important;
}

#cobertura .container {
  position: relative;
  z-index: 2;
}
"""
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write(extra_css)
    print("CSS updated: Adjusted card sizes and Cobertura styles.")

if __name__ == '__main__':
    update_html()
    update_css()
