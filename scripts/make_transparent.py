import os

def update_css():
    css_path = 'css/landing-revamp.css'
    extra_css = """
/* ==========================================================
   FINAL FIX: Fully Transparent overlay over full video
   ========================================================== */

/* Make video cover the entire card again */
.service-hero-media {
  position: absolute !important;
  inset: 0 !important;
  height: 100% !important;
  z-index: 0 !important;
}

/* Make content float at the bottom inside the video */
.service-hero-content {
  background: transparent !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  border: none !important;
  box-shadow: none !important;
  margin: 0 !important;
  padding: 30px !important;
  position: absolute !important;
  bottom: 0 !important;
  left: 0 !important;
  right: 0 !important;
  z-index: 2 !important;
}

/* Ensure text is white with a strong shadow for readability */
.service-hero-content h3, 
.service-hero-content p, 
.service-hero-cta {
  color: #ffffff !important;
  text-shadow: 0 2px 10px rgba(0,0,0,0.8), 0 4px 20px rgba(0,0,0,0.6) !important;
}

/* Make overlay a strong dark gradient at the bottom so text is perfectly readable */
.service-hero-overlay {
  background: linear-gradient(to top, rgba(0,0,0,0.9) 0%, rgba(0,0,0,0.5) 40%, rgba(0,0,0,0) 100%) !important;
  position: absolute !important;
  inset: 0 !important;
  z-index: 1 !important;
  pointer-events: none !important;
}
"""
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write(extra_css)
    print("CSS updated: transparent content overlay.")

if __name__ == '__main__':
    update_css()
