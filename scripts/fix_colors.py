import os

def fix_css():
    css_path = 'css/landing-revamp.css'
    extra_css = """
/* ==========================================================
   FIXES: Text Color & Video Composition
   ========================================================== */

/* Make glassmorphism look like a floating panel to reveal the video behind it */
.service-hero-content {
  margin: 15px !important;
  border-radius: 20px !important;
  padding: 24px !important;
  box-shadow: 0 10px 30px rgba(0,0,0,0.1) !important;
}

/* Ensure text is dark and readable against the bright glassmorphism */
.service-hero-content h3, 
.service-hero-content p, 
.service-hero-cta {
  color: #1a1a1a !important;
}

/* Adjust badges to be light with dark text for high contrast */
.service-hero-badge {
  background: white !important;
  color: #00d46e !important;
  border: 1px solid rgba(0, 0, 0, 0.05) !important;
  box-shadow: 0 4px 10px rgba(0,0,0,0.05) !important;
}

.service-hero-tags span {
  background: rgba(255, 255, 255, 0.9) !important;
  color: #333 !important;
  border: 1px solid rgba(0, 0, 0, 0.1) !important;
  box-shadow: 0 2px 5px rgba(0,0,0,0.02) !important;
}

.service-hero-overlay {
  /* Soften the overlay so the video shines through nicely */
  background: linear-gradient(to top, rgba(0,0,0,0.4) 0%, rgba(0,0,0,0.0) 100%) !important;
}
"""
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write(extra_css)
        
def bump_version():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    content = content.replace('v=46', 'v=47')
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    fix_css()
    bump_version()
    print("Fixed CSS colors and composition.")
