"""Optional offline viewer smoke check with local Chromium and Playwright."""
import sys,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport=dict(width=1080,height=810))
    errors=[]
    page.on('pageerror',lambda e: errors.append(e))
    page.goto(Path(sys.argv[1]).resolve().as_uri())
    count=page.evaluate('''()=>{
        let count=0;
        for(const option of Array.from(type.options)){
            type.value=option.value;list();
            for(let i=0;i<rows.length;i++){
                pick.selectedIndex=i;draw();get("next").click();get("prev").click();
                if(pick.selectedIndex!==i || /NaN|undefined|Infinity/.test(plot.innerHTML+get("after").textContent+get("before").textContent))throw Error("Invalid view "+i);
                for(const j of [0,scrub.max]){scrub.value=j;show()}
                count++;
            }
        }
        type.value='Oscillator';list();pick.selectedIndex=15;draw();return count;
    }''')
    assert not errors and count>=72
    for w in (1080,360):
        page.set_viewport_size(dict(width=w,height=820))
        page.evaluate('draw()')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if len(sys.argv)>2:page.screenshot(path=str(Path(sys.argv[2])/('chart%d.png'%w)))
    print(count,'views verified, desktop and narrow layouts, no uncaught page errors.')
    browser.close()
