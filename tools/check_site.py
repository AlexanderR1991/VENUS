"""Verify the public landing page at the project subpath with a local server."""
import hashlib
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

base="https://alexanderr1991.github.io/VENUS/" if "--live" in sys.argv else "http://127.0.0.1:8000/VENUS/"
assert hashlib.sha256(Path("site/media/zuhause.jpg").read_bytes()).hexdigest()=="4ce1830ffd4c74c5675d05fbd5588dee809dced9e92c3a0d822f83caa1677911"
assert Path("site/media/maxwell-montes.png").read_bytes()==Path("atlas/tiles/PIA00149-Left.png").read_bytes()

if "--live" in sys.argv:
    for asset in ["index.html", "en.html", "venus.css", "venus.js", "media/a3.jpg", "media/zuhause.jpg",
                  "media/maxwell-montes.png", "media/maxwell.webp", "media/globe.webp", "media/hubble.png",
                  "water-model.js", "planet.js", "planet.css", "media/coast.png", "media/gtdr.png", "media/ocean.png"]:
        expected = Path("site", asset).read_bytes()
        with urlopen(base + asset, timeout=20) as response:
            assert response.status == 200 and response.read(len(expected) + 1) == expected, asset
        print("Verified", asset, len(expected))

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
    for w,h,lang in [(1366,820,"index"),(390,850,"index"),(320,800,"index"),(1280,790,"en"),(768,900,"en"),(940,810,"index")]:
        p=browser.new_page(viewport={"width":w,"height":h},reduced_motion="reduce")
        p.set_default_timeout(15000)
        errors=[]
        p.on("pageerror",lambda e: errors.append(str(e)))
        assert p.goto(base+("en.html" if lang=="en" else "")).ok
        p.locator("main img").evaluate_all("(els)=>Promise.all(els.map(e=>{e.loading='eager';return e.decode()}))")
        print("TESTED",w,lang,p.title(),p.evaluate("document.documentElement.scrollWidth"))
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        assert p.locator("main h1").inner_text().endswith("Teleskop?" if lang=="index" else "telescope?")
        assert p.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].every(a=>document.getElementById(a.hash.slice(1)))")
        assert p.locator(".origin img").evaluate("x=>x.naturalWidth===2016&&x.naturalHeight===3020")
        p.locator("[data-view=map]").click()
        p.locator("dialog").wait_for()
        p.keyboard.press("Escape")
        assert not p.locator("#shifts").is_visible()
        p.locator("#switch").click()
        assert p.locator("#shifts").is_visible()
        p.locator("#switch").click()
        assert not p.locator("#shifts").is_visible()
        p.locator("#mark").click()
        assert not p.locator("#ring").is_visible()
        p.locator("#magnify").click()
        assert "12 km" in p.locator(".crop span").inner_text()
        p.locator(".planet-link").click()
        assert p.url.endswith("#wasser")
        p.locator("#ocean").wait_for()
        assert p.locator("#fraction").inner_text().startswith("58,8" if lang=="index" else "58.8")
        assert p.locator("#level").inner_text()=="+832 m"
        assert p.locator(".place b").all_inner_texts()==["+52 m","+67 m","+57 m"]
        p.locator("#flat-view").click()
        assert p.locator(".pin:visible").count()==3
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        p.locator(".pin").nth(1).click()
        assert p.locator(".place").nth(1).get_attribute("aria-pressed")=="true"
        p.locator("#ocean").press("ArrowLeft")
        p.locator("[data-gel='0']").click()
        assert p.locator("#level").inner_text()=="—"
        p.locator("[data-gel='500']").click()
        assert p.locator(".place b.below").count()==3
        p.locator("#water-depth").press("ArrowRight")
        assert p.locator("#depth").inner_text()=="510 m"
        p.locator("#default-view").click()
        assert p.locator("#level").inner_text()=="+832 m"
        p.locator(".math summary").click()
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        p.locator(".origin figure a[data-view]").click()
        p.locator("#zoom").click()
        assert p.locator("#large").evaluate("e=>e.offsetWidth===2016")
        p.locator("#close").click()
        assert not errors,errors
        p.locator("nav a[href='#mitmachen']").click()
        assert p.url.endswith("#mitmachen")
        p.locator("#mitmachen summary").click()
        assert p.locator("#mitmachen details").get_attribute("open") is not None
        assert "issues/new?" in p.locator("#mitmachen .primary").get_attribute("href")
        if w==1366:
            p.locator("a.atlas").click()
            p.locator("canvas#map").wait_for(timeout=14000)
            assert "Magellan" in p.title()
            print("Atlas loaded", p.title())
        p.close()
    browser.close()
