import re

def upgrade_css():
    css_path = 'css/landing-revamp.css'
    
    extra_css = """
/* ==========================================================
   PREMIUM UI UPGRADES (Servicios & Como Funciona)
   ========================================================== */

/* --- FLOATING BACKGROUND SHAPES --- */
@keyframes floatIcon {
  0% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(-20px) rotate(5deg); }
  100% { transform: translateY(0px) rotate(0deg); }
}

@keyframes pulseGlow {
  0% { opacity: 0.3; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.1); }
  100% { opacity: 0.3; transform: scale(1); }
}

.bg-shapes-container {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
  overflow: hidden;
}

.bg-shape {
  position: absolute;
  opacity: 0.04;
  animation: floatIcon 8s ease-in-out infinite;
}

.bg-glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  z-index: -1;
  animation: pulseGlow 10s ease-in-out infinite;
}

.services.section .bg-glow-1 {
  top: 10%; left: -5%; width: 400px; height: 400px; background: #00d46e;
}
.services.section .bg-glow-2 {
  bottom: 10%; right: -5%; width: 500px; height: 500px; background: #007aff;
}

.how-it-works.section .bg-glow-1 {
  top: 20%; right: -10%; width: 400px; height: 400px; background: #ff9f00;
}
.how-it-works.section .bg-glow-2 {
  bottom: 0%; left: -5%; width: 300px; height: 300px; background: #00d46e;
}

/* Ensure content stays above backgrounds */
.services.section .container,
.how-it-works.section .container {
  position: relative;
  z-index: 2;
}

/* --- SERVICIOS SECTION UPGRADE --- */
.service-hero-card {
  border: 1px solid rgba(255,255,255,0.8) !important;
  box-shadow: 0 20px 40px rgba(0,0,0,0.06) !important;
  transition: transform 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.5s ease !important;
  border-radius: 24px !important;
  overflow: hidden;
  background: white;
}
.service-hero-card:hover {
  transform: translateY(-8px) scale(1.01) !important;
  box-shadow: 0 35px 60px rgba(0, 212, 110, 0.15) !important;
  border-color: rgba(0, 212, 110, 0.3) !important;
}

/* Glassmorphism for the content area */
.service-hero-content {
  background: rgba(255, 255, 255, 0.85) !important;
  backdrop-filter: blur(16px) !important;
  -webkit-backdrop-filter: blur(16px) !important;
  border-top: 1px solid rgba(255, 255, 255, 0.9) !important;
  padding: 30px !important;
  position: relative;
  z-index: 2;
}
.service-hero-media {
  border-radius: 24px 24px 0 0 !important;
  overflow: hidden;
}
.service-hero-media img, .service-hero-media video {
  transition: transform 0.8s ease !important;
}
.service-hero-card:hover .service-hero-media img,
.service-hero-card:hover .service-hero-media video {
  transform: scale(1.05) !important;
}

/* --- COMO FUNCIONA UPGRADE --- */
.steps-grid {
  position: relative;
}
/* Glowing connecting line */
.steps-grid::before {
  content: '';
  position: absolute;
  top: 60px; /* Adjust based on step-icon-wrap height */
  left: 10%;
  width: 80%;
  height: 4px !important;
  background: linear-gradient(90deg, rgba(0,212,110,0.1) 0%, rgba(0,212,110,1) 50%, rgba(0,212,110,0.1) 100%) !important;
  box-shadow: 0 0 15px rgba(0,212,110,0.4) !important;
  border-radius: 2px;
  z-index: 0;
}
@media (max-width: 991px) {
  .steps-grid::before { display: none !important; }
}

.step-card {
  background: linear-gradient(145deg, #ffffff, #f8fafc) !important;
  border: 1px solid rgba(0,212,110,0.1) !important;
  box-shadow: 0 15px 35px rgba(0,0,0,0.04) !important;
  transition: all 0.4s ease !important;
  border-radius: 20px !important;
  padding: 40px 30px !important;
  position: relative;
  z-index: 1;
}
.step-card:hover {
  transform: translateY(-12px) !important;
  box-shadow: 0 30px 60px rgba(0, 212, 110, 0.12) !important;
  border-color: rgba(0, 212, 110, 0.4) !important;
  background: linear-gradient(145deg, #ffffff, #ffffff) !important;
}

.step-icon-wrap {
  background: rgba(0, 212, 110, 0.08) !important;
  color: #00d46e !important;
  border: 2px solid rgba(0, 212, 110, 0.2) !important;
  box-shadow: inset 0 0 20px rgba(0,212,110,0.05), 0 10px 20px rgba(0,212,110,0.1) !important;
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
  position: relative;
  z-index: 2;
  background-color: white !important;
}
.step-card:hover .step-icon-wrap {
  background: #00d46e !important;
  color: white !important;
  border-color: #00d46e !important;
  transform: scale(1.15) translateY(-5px) !important;
  box-shadow: 0 15px 30px rgba(0, 212, 110, 0.4) !important;
}

.step-badge {
  background: linear-gradient(90deg, #ff9f00, #ffc107) !important;
  box-shadow: 0 4px 12px rgba(255, 159, 0, 0.4) !important;
  color: white !important;
  font-weight: 800 !important;
  border-radius: 20px !important;
  letter-spacing: 1px;
}
"""
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write(extra_css)
    print("Injected CSS upgrades.")

def upgrade_html():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # SVG Backgrounds for Servicios
    bg_servicios = """
      <div class="bg-shapes-container">
        <div class="bg-glow bg-glow-1"></div>
        <div class="bg-glow bg-glow-2"></div>
        <svg class="bg-shape" style="top: 15%; left: 5%; width: 120px; animation-delay: 0s;" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/></svg>
        <svg class="bg-shape" style="top: 60%; right: 5%; width: 150px; animation-delay: 1.5s;" viewBox="0 0 24 24" fill="currentColor"><path d="M19 6h-2c0-2.76-2.24-5-5-5S7 3.24 7 6H5c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm-7-3c1.66 0 3 1.34 3 3H9c0-1.66 1.34-3 3-3zm7 17H5V8h14v12zm-7-8c-1.66 0-3-1.34-3-3H7c0 2.76 2.24 5 5 5s5-2.24 5-5h-2c0 1.66-1.34 3-3 3z"/></svg>
      </div>
"""
    # SVG Backgrounds for Como Funciona
    bg_como = """
      <div class="bg-shapes-container">
        <div class="bg-glow bg-glow-1"></div>
        <div class="bg-glow bg-glow-2"></div>
        <svg class="bg-shape" style="top: 20%; left: 10%; width: 100px; animation-delay: 0.5s;" viewBox="0 0 24 24" fill="currentColor"><path d="M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm0 10.99h7c-.53 4.12-3.28 7.79-7 8.94V12H5V6.3l7-3.11v8.8z"/></svg>
        <svg class="bg-shape" style="bottom: 10%; right: 8%; width: 130px; animation-delay: 2s;" viewBox="0 0 24 24" fill="currentColor"><path d="M20 8h-3V4H3c-1.1 0-2 .9-2 2v11h2c0 1.66 1.34 3 3 3s3-1.34 3-3h6c0 1.66 1.34 3 3 3s3-1.34 3-3h2v-5l-3-4zM6 18.5c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5zm13.5-9l1.96 2.5H17V9.5h2.5zm-1.5 9c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5z"/></svg>
      </div>
"""
    
    # Inject before the container of servicios
    if 'id="servicios">' in content:
        content = content.replace('<section class="services section" id="servicios">', '<section class="services section" id="servicios">\n' + bg_servicios)
        
    # Inject before the container of como-funciona
    if 'id="como-funciona"' in content:
        # It's <section class="how-it-works section" id="como-funciona" data-testid="how-it-works-section">
        # Let's use regex
        content = re.sub(r'(<section[^>]*id="como-funciona"[^>]*>)', r'\1\n' + bg_como, content)

    # Bump version
    content = content.replace('v=45', 'v=46')

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Injected HTML shapes and bumped version.")

if __name__ == "__main__":
    upgrade_css()
    upgrade_html()
