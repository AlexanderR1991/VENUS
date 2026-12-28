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
    atlas=Path("VENUS-01.html").resolve().as_uri()
    # Open a deep link from cold, then follow three links in the same document.
    for code in ('PIA00242','PIA00218','PIA00201','PIA00205'):
        page.goto(atlas+'#'+code)
        page.wait_for_function("""code => ready && sites[selected].id===code &&
          $('source').textContent.includes('FMAP · '+sites[selected].name) &&
          $('photo').complete && $('photo').naturalWidth>0""",arg=code)
        assert page.locator('#study').is_hidden()
        assert page.locator('#radar').get_attribute('aria-pressed')=='true'
        assert page.locator('#meta').inner_text().endswith('58 × 38 km pro Ausschnitt')
        assert page.evaluate("""() => {
          const t=tiles[selected], a=project(t.north,t.west), b=project(t.south,t.east);
          return a[0]>0 && a[1]>0 && b[0]<W && b[1]<H && b[0]-a[0]>W*.85 &&
            $('place').options.length===14 && $('counter').textContent.endsWith(' / 14');
        }""")
    page.locator('#segments').wait_for()
    assert page.locator('#segment option').count()==2
    assert '10,80 km' in page.locator('#segment option').first.inner_text()
    page.click('#focusline')
    page.wait_for_function("() => {const a=sites[selected];return endpoints(a.tile,a.lines[0]).every(([x,y])=>{const [u,v]=project(x,y);return u>0 && u<W && v>0 && v<H}) && zoom>300}")
    page.click('#lines')
    page.locator('#segments').wait_for(state="hidden")
    page.click('#lines')
    page.locator('#segments').wait_for()
    page.click('#height')
    page.locator('#lines').wait_for(state="hidden")
    for code in ('BETA-E','BETA-SE','BETA-N'):
        page.goto(atlas+'#'+code)
        page.wait_for_function("id=>sites[selected].id===id && $('source').textContent.includes(sites[selected].name)",arg=code)
        page.locator('#beta').wait_for()
        assert page.locator('#photoid').inner_text().startswith('PIA00205')
        assert page.locator('#lines').is_visible()==(code=='BETA-N')
    assert '14,40 km' in page.locator('#segment option').first.inner_text()
    page.click('#betafit')
    page.locator('#betanote').wait_for()
    assert page.locator('#segments').is_hidden()
    assert page.evaluate('''() => sites.filter(s=>s.trace).every(s=>{
      const t=s.tile, a=project(t.north,t.west), b=project(t.south,t.east);
      return a[0]>=0 && a[1]>=0 && b[0]<W && b[1]<H
    })''')
    page.screenshot(path='beta-test.jpg')
    page.click('#betamode')
    page.locator('#betanote').wait_for(state="hidden")
    page.goto(atlas)
    page.reload()
    page.wait_for_function("document.getElementById('loading').hidden",timeout=30000)
    def snap(name):
        page.wait_for_timeout(410)
        page.screenshot(path='docs/'+name+'.jpg',type='jpeg',quality=89)
    snap("venus")
    assert page.locator('#scale span').all_text_contents()==['Orange 0','Lila 2','Blau 6','Grün 2','Weiß 2','Grau 2']
    assert page.evaluate("""() => [...$('place').options].every((o,i)=>sites[o.value].rank===i)
        && pins.every(p=>p.fill===data.scale[sites[p.i].grade].hex)
        && $('grade').textContent.startsWith('Lila')""")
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
        assert page.locator('#study').is_visible()
        assert page.locator('#field option').count()==9
        assert page.locator('#meta').inner_text().endswith('115 × 58 km pro Ausschnitt')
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
    assert page.locator('#lines').is_hidden() and page.locator('#segments').is_hidden()
    page.click('#other')
    page.locator('#lines').wait_for()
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
    # The two Ovda pins are closer than a single touch target at globe scale.
    page.goto(atlas+'#PIA00242')
    page.wait_for_function("ready && sites[selected].id==='PIA00242' && zoom>100")
    page.click('#home')
    page.select_option('#place',page.evaluate("String(sites.findIndex(s=>s.id==='PIA00242'))"))
    page.wait_for_function("pins.some(p=>sites[p.i].id==='PIA00218' && Math.abs(p.x-W/2)<1)")
    point=page.evaluate("""() => {
      const {x,y}=pins.find(p=>sites[p.i].id==='PIA00218');
      return {x,y}
    }""")
    page.locator('#map').click(position=point)
    assert page.evaluate("sites[selected].id==='PIA00218'")
    page.click('#zoomtile')
    page.wait_for_function("$('source').textContent.includes('FMAP · '+sites[selected].name)")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    print('VALID desktop, mobile, 14 tiles, 56 fields, deep links, nearest pin, opposite look, round trips, modal, layers')
    browser.close()
