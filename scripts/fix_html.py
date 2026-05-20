import re

def fix_sw():
    with open('index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    # The broken block looks like:
    #     if ('serviceWorker' in navigator) {
    #       window.addEventListener('load', () => {
    #             reg.addEventListener('updatefound', () => {
    
    broken_block = """  <script>
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', () => {
            reg.addEventListener('updatefound', () => {"""
            
    fixed_block = """  <script>
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js?v=13')
          .then(reg => {
            console.log('[SW] Registered:', reg.scope);
            reg.update();
            if (reg.waiting) {
              reg.waiting.postMessage({ type: 'SKIP_WAITING' });
            }
            reg.addEventListener('updatefound', () => {"""
            
    if broken_block in html:
        html = html.replace(broken_block, fixed_block)
        print("Fixed SW registration.")
    else:
        print("Could not find broken block. Please check manually.")
        
    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(html)

if __name__ == '__main__':
    fix_sw()
