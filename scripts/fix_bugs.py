import os
import re

def fix_gsap():
    js_path = 'js/gsap-animations.js'
    with open(js_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Restore the incorrectly modified trigger: parent
    # The previous tool changed trigger: parent to trigger: '.business-swiper' near line 192.
    # It looks like it was in animateSteps or similar.
    # Let's just find `.business-swiper` in a scrollTrigger that also has toggleActions
    # and replace it back to parent if it was inside a context that makes sense.
    # Actually, it's safer to just get the file from git for that specific line? No, I'll just fix it manually.
    
    # Let's fix the actual bento cards trigger:
    if "trigger: '.business-bento'" in content:
        content = content.replace("trigger: '.business-bento'", "trigger: '.business-swiper'")
    
    # What did the tool modify?
    # -            trigger: parent,
    # +            trigger: '.business-swiper',
    #              start: 'top 80%',
    # -            once: true,
    # +            toggleActions: 'play none none none'
    
    # I will reverse this specific bad edit:
    bad_edit = """          scrollTrigger: {
            trigger: '.business-swiper',
            start: 'top 80%',
            toggleActions: 'play none none none'
          },"""
    
    good_edit = """          scrollTrigger: {
            trigger: parent,
            start: 'top 80%',
            once: true,
          },"""
          
    if bad_edit in content:
        content = content.replace(bad_edit, good_edit)
        
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed gsap-animations.js")

def fix_html():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Remove the duplicate initPreloader from index.html
    # It's between <!-- PRELOADER INITIALIZATION ... --> and // Initialize preloader immediately
    
    block_start = content.find('const initPreloader = () => {')
    block_end = content.find('initPreloader();', block_start)
    if block_start != -1 and block_end != -1:
        # We find the <script> tag before block_start
        script_start = content.rfind('<script>', 0, block_start)
        script_end = content.find('</script>', block_end) + len('</script>')
        
        if script_start != -1 and script_end != -1:
            # Remove the whole script block
            content = content[:script_start] + content[script_end:]
            print("Removed redundant initPreloader block from index.html")
            
    # Bump versions
    content = content.replace('v=42', 'v=43')
    
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    fix_gsap()
    fix_html()
