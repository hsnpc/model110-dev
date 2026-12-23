"""Exercise the offline viewer on local Chromium with Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys, os
page_file=Path(sys.argv[1]) if len(sys.argv)>1 else Path('index.html')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1320,'height':1120})
    exceptions=[]
    page.on('pageerror',lambda e:exceptions.append(str(e)))
    page.on('console',lambda m:exceptions.append(m.text) if m.type=='error' else None)
    page.goto(page_file.absolute().as_uri())
    assert not exceptions,exceptions
    assert page.evaluate('cases.length')==2880
    assert page.evaluate('src.length')==96
    assert page.evaluate('stats')==[[[1712,1713,1715],[1630,1631,1632],[246,241,232],[81,72,67]],[[719,719,716],[662,662,659],[334,334,340],[265,265,271]]]
    assert page.evaluate('found.length')==18
    assert page.evaluate('new Set(cases.map(r=>[r.s,r.a,r.p,r.m].join("/"))).size')==2880
    for w in (1320,980,800,775,620,390,320):
        page.set_viewport_size({'width':w,'height':1060})
        page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),w
        assert page.evaluate("Math.abs($('plot').clientWidth-layout.w)<1"),w
        assert page.evaluate("!/(NaN|Infinity|undefined)/.test($('plot').innerHTML)")
        if '--png' in sys.argv and w in (390,1320,320):
            page.screenshot(path=f'view-{w}.png',full_page=True)
        page.click('#inspect')
        assert page.evaluate("guide===1 && found.length===6 && current.sc[1][2].d>=0")
        page.click('#next')
        assert page.evaluate('pos===1')
        page.click('#prev')
        assert page.evaluate('pos===0')
        page.click('#flip')
        assert page.evaluate('found.length===2&&current.a===5')
        page.click('#same')
        assert page.evaluate('found.length===30')
        page.click('#pitch')
        assert page.evaluate("pitch&&span[0]===-500&&$('line4')")
        page.click('#line4')
        page.click('#error')
        page.select_option('#view','fine')
        page.click('#line5')
        page.locator('#slider').focus()
        page.keyboard.press('Home')
        assert page.evaluate("idx===layout.start")
        page.click('#plot')
        assert page.evaluate("idx>layout.start && idx<layout.end")
        page.select_option('#view','score')
        page.fill('#query','no_match')
        assert page.is_visible('#empty')
        page.click('#clear')
        assert page.evaluate('found.length===2880')
        if w<776:
            page.select_option('#mobile','203')
            assert page.evaluate('pos===203')
        else:
            page.click('#nextPage')
            assert page.evaluate('pos===8')
        page.click('#filters summary')
        page.select_option('#direction','down')
        assert page.evaluate('found.length===1440')
        page.click('#reset')
        page.click('#legacy')
        page.select_option('#cohort','changed')
        assert not exceptions,exceptions
        print('PASS width',w,flush=True)
    assert page.evaluate("""()=>{for(let r of cases) {
        for (const g of [0,1]) {
            for(const q of r.sc[g]){
                if(q.d>=0 && !(q.a>=0 && q.e && q.d>q.a))return false;
                if(q.u && (!q.one||q.end))return false;
            }
        }
    }return true;}""")
    print('All 2,880 cases across both guides and three builds passed.')
    browser.close()
