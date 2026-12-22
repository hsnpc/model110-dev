"""Render the release HTML at phone dimensions using host-native frame logs."""
import os
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

assets=Path(os.environ["SRC"]).resolve().parent/'assets'
url=(assets/'index.html').as_uri()
samples=[
 ("01-pro-strobe",4,dict(appMode="pro",proCategory="chromatic",proInstId="pro_chromatic",proTuningId="pro_chr_all",showChromaticBar=True)),
 ("02-basic-guitar",3,dict(appMode="basic",basicPresetId="basic_gtr_3x3",basicShowOctave=True)),
 ("03-basic-chromatic",0,dict(appMode="basic",basicModel="clip-lcd",basicPresetId="basic_chromatic")),
 ("04-violin-presets",2,dict(appMode="pro",proCategory="bowed",proInstId="violin",proTuningId="vln_4"),"presets"),
]
def capture(browser,locale,filename,example,prefs,view=""):
    target=Path(locale)/f"{filename}.png"
    page=browser.new_page(viewport={'width':450,'height':800},device_scale_factor=2.4,locale=locale,is_mobile=True,has_touch=True,color_scheme='dark')
    page.on("pageerror",lambda err: print(err))
    prefs=dict(prefs,lang=locale[:2],langUserSet=True)
    frames=[json.loads(f) for f in Path(f"tmp/{example}.jsonl").read_text().splitlines()]
    assert frames[-1]["mono"]["status"]=="tracked"
    page.add_init_script("""
    localStorage.setItem("tuner110.state.v3",JSON.stringify(%s));
    const frames=%s;
    window.AndroidBridge={
       startTuner:()=>true,isSystemDarkMode:()=>true,
       pollTunerFrame:()=>JSON.stringify(frames[Math.min(frames.length-1,Math.floor(performance.now()*48/1144))])
    };
    """ % (json.dumps(prefs),json.dumps(frames)))
    page.goto(url)
    page.wait_for_selector("html[data-app-ready=true]")
    page.evaluate('document.fonts.ready')
    page.wait_for_timeout(1600)
    if view=="presets":
        page.locator("#btnOpenProPresets").tap()
        page.wait_for_selector("#proPresetDialog[open]")
        page.wait_for_timeout(850)
    page.screenshot(path=target)
    print(target,flush=True)
    page.close()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
    for l in ["en-US","ko-KR"]:
        Path(l).mkdir(exist_ok=True)
        for item in samples:
            capture(browser,l,*item)
    browser.close()
