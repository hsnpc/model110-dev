"""Optional local smoke test with Playwright and Chromium. No web connection is needed."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys,shutil
file=Path(sys.argv[1]).resolve();assert file.is_file()
with sync_playwright()as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--disable-dev-shm-usage'])
    for width in (1280,375):
        page=browser.new_page(viewport=dict(width=width,height=950))
        page.set_default_timeout(60000)
        errors=[];external=[]
        page.on('pageerror',lambda x:errors.append(str(x)))
        page.on('request',lambda x:external.append(x.url) if not x.url.startswith(('file:','data:')) else None)
        page.goto(file.as_uri(),wait_until='load',timeout=90000)
        def items():return page.locator('#picker option').count()
        def choose(t):return page.locator('#tag').select_option(t)
        def value(k):return page.locator('#'+k).inner_text()
        assert items()==53 and 'plk_han' in value('case')
        assert page.locator('#rows tr').count() ==10
        assert page.locator('#plot path[stroke-linejoin]').count()==2
        a=value('meta')
        page.locator('#next').click()
        assert a!=value('meta')
        page.locator('#prev').click()
        assert a==value('meta')
        page.locator('#old').check()
        assert page.locator('#plot path[stroke-linejoin]').count()==3
        page.locator('#cursor').press('Home')
        assert 'dev15' in value('point') and 'dev17' in value('point')
        page.locator('#sign').select_option('1')
        assert items()==0 and page.locator('#detail').is_hidden()
        page.locator('#sign').select_option('0')
        for name,count in [('shared',46),('new_arrival',53),('all',1446)]:
            choose(name)
            assert items()==count,(name,count,items())
        page.locator('#source').select_option('plk_cg_058_014')
        assert 0<items()<1446
        page.locator('#source').select_option('')
        choose('added')
        assert items()>0 and page.locator('#detail').is_visible()
        page.locator('#mode').select_option('standard')
        page.locator('#mode').select_option('')
        assert 'NaN' not in page.locator('#plot').inner_html()
        assert 'undefined' not in page.locator('body').inner_text()
        assert page.evaluate('document.documentElement.scrollWidth')<=width
        assert not errors and not external,(errors,external)
        if os.getenv('SCREENSHOTS'):
            page.locator('#cases').screenshot(path=str(Path(os.environ['SCREENSHOTS'])/f'{width}.png'))
        print('Passed offline viewer',width,'px',page.locator('#rows tr').count(),'panels',items(),'added departures')
        page.close()
    browser.close()
