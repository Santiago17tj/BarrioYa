import os

def update_css():
    css_path = 'css/landing-revamp.css'
    extra_css = """
/* ==========================================================
   FINAL POLISH: Dark Glassmorphism & Cobertura Background
   ========================================================== */

/* Change the "bone white" glassmorphism to a sleek dark premium glass */
.service-hero-content {
  background: rgba(15, 27, 46, 0.75) !important; /* Dark blue/black */
  backdrop-filter: blur(20px) !important;
  -webkit-backdrop-filter: blur(20px) !important;
  border: 1px solid rgba(255, 255, 255, 0.15) !important;
  border-top: 1px solid rgba(255, 255, 255, 0.3) !important;
}

.service-hero-content h3, 
.service-hero-content p, 
.service-hero-cta {
  color: #ffffff !important; /* White text for dark glass */
}

.service-hero-badge {
  background: rgba(0, 212, 110, 0.2) !important;
  color: #00d46e !important;
  border: 1px solid rgba(0, 212, 110, 0.4) !important;
}

/* Give the Cobertura section its own vibrant identity */
#cobertura {
  background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%) !important; /* Very soft premium green background */
  position: relative;
  border-radius: 40px; /* Optional: make it look like a huge card */
  margin: 40px 20px;
  padding: 80px 20px;
  box-shadow: inset 0 0 100px rgba(0,212,110,0.1);
}

/* Make the title pop in the green section */
#cobertura .section-title {
  color: #0F1B2E !important;
}

/* Make the floating SVGs in Cobertura more visible but still subtle */
#cobertura .bg-shape {
  color: rgba(0, 212, 110, 0.1) !important;
}

#cobertura .stat-card {
  background: #ffffff !important;
  border: 1px solid rgba(0, 212, 110, 0.2) !important;
}
"""
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write(extra_css)

def bump_version():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    content = content.replace('v=48', 'v=49')
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    update_css()
    bump_version()
    print("Applied dark glassmorphism and cobertura background.")
