"""Open the extracted reader in Chromium and verify all chart paths without network access."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,shutil
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True,args=['--disable-dev-shm-usage'])
    page=b.new_page()
    errors=[];requests=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('request',lambda r:requests.append(r.url))
    page.goto(Path(sys.argv[1]).resolve().as_uri())
    for w in (1200,390):
        page.set_viewport_size(dict(width=w,height=920))
        page.wait_for_timeout(200)
        result=page.evaluate("""()=>{
          let total=0, invalid=[];
          for(let i=0;i<$('group').options.length;i++){
             $('group').selectedIndex=i;filter();
             for(let j=0;j<series.length;j++){
                const svg=$('plot').outerHTML;
                if(/NaN|undefined|Infinity/.test(svg)||!svg.includes('stroke-linejoin')||!$('clock').textContent.endsWith('ms')||$('trial').selectedIndex!==j)invalid.push([i,j]);
                total++;$('next').click()
             }
             if($('trial').selectedIndex!==0)invalid.push('wrap');
             $('prev').click();if($('trial').selectedIndex!==series.length-1)invalid.push('back')
          }
          $('group').selectedIndex=0;filter();$('on2').click();$('on2').click();
          return [total,invalid,document.documentElement.scrollWidth<=window.innerWidth]
        }""")
        assert result==[468,[],True],(result,errors)
        print('PASS',w,'px, all 468 trials, finite values, navigation and page bounds')
        if len(sys.argv)>2:page.screenshot(path=str(Path(sys.argv[2])/('viewer%d.png'%w)),full_page=True)
    b.close()
    assert not errors and all(u.startswith('file:')for u in requests),(errors,requests)
    print('Offline requests verified')
