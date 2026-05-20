import re

def strip_bento_gsap():
    js_path = 'js/gsap-animations.js'
    with open(js_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # We want to completely eliminate `animateBentoCards` from execution and definition
    
    # Remove the call
    content = content.replace('animateBentoCards();', '// animateBentoCards();')
    
    # We could remove the function, but just commenting out the call is enough to prevent GSAP from hiding the cards.
    
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("Disabled animateBentoCards in GSAP.")
    
def bump_cache():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    content = content.replace('v=43', 'v=44')
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    strip_bento_gsap()
    bump_cache()
