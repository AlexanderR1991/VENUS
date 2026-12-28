"""Run against the downloaded, standalone file in a network-blocked Chromium context."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

Path("docs").mkdir(exist_ok=True)
with sync_playwright() as pw:
    chrome=shutil.which("google-chrome") or shutil.which("chromium")
    browser=pw.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1440,"height":920},offline=True)
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("console",lambda msg: print('BROWSER',msg.text[:250]) if msg.type=='error' else None)
    page.goto(Path("VENUS-01.html").resolve().as_uri())
    page.wait_for_function("document.getElementById('loading').hidden",timeout=30000)
    def snap(name):
        page.wait_for_timeout(410)
        page.screenshot(path='docs/'+name+'.jpg',type='jpeg',quality=89)
    snap("venus")
    assert page.evaluate("""() => {
        for(const [a,b] of [[0,0],[12,8],[65,6],[-42,166],[3,-179],[89,76]]){
          lat=a;lon=b;
          const pt=project(a-.5,b+1);
          const hit=unproject(pt[0],pt[1]);
          if(!hit || Math.abs(hit[0]-a+.5)>1e-6 || Math.abs(wrap(hit[1]-b-1))>1e-6)return false;
        }
        home();return true
    }""")
    for i in [0,1,2,4,5,6,3]:
        page.select_option('#place',str(i))
        page.click('#zoomtile')
        page.wait_for_function("document.getElementById('source').textContent.includes('FMAP') && document.getElementById('source').textContent.includes(document.getElementById('name').textContent)")
        n=page.evaluate("""() => {
          const g=canvas.getContext('2d'),x=canvas.width/2,y=canvas.height/2;
          const p=g.getImageData(x-80,y-80,160,160).data;
          const values=new Set();
          for(let k=0;k<p.length;k+=4)values.add(p[k]);
          return values.size
        }""")
        print('CHECK region',i,n)
        assert n>40
    snap('jeanne')
    page.click('#thumb')
    assert page.locator('#detail').is_visible()
    page.click('#close')
    page.select_option('#place','5')
    page.select_option('#field','PIA00106-A1')
    page.wait_for_function("document.getElementById('info').textContent.includes('57°')")
    snap('maat')
    page.click('#other')
    page.wait_for_function("document.getElementById('source').textContent.includes('Gegenblick')")
    page.click('#other')
    page.click('#home')
    page.click('#height')
    page.click('#grid')
    snap('gtdr')
    page.set_viewport_size({"width":390,"height":844})
    page.click('#copper')
    page.wait_for_timeout(350)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.select_option('#place','4')
    page.click('#zoomtile')
    page.wait_for_function("document.getElementById('source').textContent.includes('Adivar')")
    assert not errors,errors
    print('VALID desktop, mobile, 7 tiles + opposite look, round trips, modal, layers')
    browser.close()
