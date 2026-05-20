import os

def add_swiper_css():
    html_path = 'index.html'
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    if "swiper-bundle.min.css" not in content:
        # Find the landing-revamp link and insert Swiper CSS after it
        target = '<link rel="stylesheet" href="css/landing-revamp.css?v=44">'
        replacement = target + '\n  <!-- Swiper CSS -->\n  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swiper@11/swiper-bundle.min.css" />'
        
        if target in content:
            content = content.replace(target, replacement)
            
            # Bump cache just in case
            content = content.replace('v=44', 'v=45')
            
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print("Successfully added Swiper CSS and bumped version to v=45")
        else:
            print("Error: Could not find target link in index.html")
    else:
        print("Swiper CSS is already present.")

if __name__ == '__main__':
    add_swiper_css()
