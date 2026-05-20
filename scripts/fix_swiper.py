import os

def fix_css():
    css_path = 'css/landing-revamp.css'
    with open(css_path, 'rb') as f:
        content = f.read().decode('utf-8', errors='ignore')
    
    # Fix overflow visible
    content = content.replace('overflow: visible;', 'overflow: hidden; padding: 20px 20px 60px 20px;')
    
    # Fix the messy hotfix at the end
    hotfix_start = content.find('/* === HOTFIX: SWIPER HEIGHT COLLAPSE === */')
    if hotfix_start != -1:
        content = content[:hotfix_start]
        
    new_hotfix = """/* === SWIPER FIXES === */
.business-swiper {
  overflow: hidden !important;
  padding: 10px 5px 60px 5px !important;
}
.business-swiper .swiper-slide {
  height: auto; 
}
.business-swiper .bento-card {
  height: 100%; 
  margin: 0;
}
.business-swiper .bento-card:hover {
  transform: translateY(-4px);
}
"""
    content += new_hotfix
    
    with open(css_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed CSS.")

def fix_js():
    js_path = 'js/gsap-animations.js'
    with open(js_path, 'rb') as f:
        content = f.read().decode('utf-8', errors='ignore')
        
    old_swiper_js = """function initSwiper() {
    if (typeof Swiper !== 'undefined' && document.querySelector('.business-swiper')) {
      new Swiper('.business-swiper', {
        slidesPerView: 1,
        spaceBetween: 20,
        loop: true,
        centeredSlides: false,
        autoplay: {
          delay: 4000,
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
  }"""
  
    new_swiper_js = """function initSwiper() {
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
  }"""
    
    content = content.replace(old_swiper_js, new_swiper_js)
    
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed JS.")

def bump_cache():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    content = content.replace('css/landing-revamp.css?v=40', 'css/landing-revamp.css?v=41')
    content = content.replace('js/gsap-animations.js?v=38', 'js/gsap-animations.js?v=41')
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Bumped cache.")

if __name__ == '__main__':
    fix_css()
    fix_js()
    bump_cache()
