import base64, json, shutil, hashlib, sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from urllib.request import urlopen

def emit(key,raw):
    data=base64.b64encode(raw).decode('ascii')
    print('VENUSFILE',key,hashlib.sha256(raw).hexdigest(),len(raw))
    for i in range(0,len(data),4800):
        print('VENUSDATA',key,i,data[i:i+4800])

live=sys.argv[-1]=='live'
base='https://alexanderr1991.github.io/VENUS/' if live else 'http://127.0.0.1:8000/site/'
def checked(url):
    with urlopen(url, timeout=30) as f:
        assert f.status==200
        return f.read()
import time
for wait in (0,10,15,20,25,30,45):
    time.sleep(wait)
    gallery=json.loads(checked(base+'media/radar/gallery.json'))
    if len([r for r in gallery['rows'] if r['job']=='B260-160']) == 16:
        break
if live:
    for resource in ['media/radar/scan-progress.json','media/radar/gallery.json','media/radar/priorities.json','media/radar/second-look.json']:
        assert checked(base+resource)==(Path('checked/site')/resource).read_bytes()
    print('VERIFIED live progress, gallery, priorities, second look against merge')
rows=[r for r in gallery['rows'] if r['job']=='B260-160']
assert len(rows)==16 and {r['side'] for r in rows}=={'Left','Right'} and len({r['window'] for r in rows})==8
for row in rows:
    for name in ['image','detail']:
        if row.get(name):
            path=row[name]
            assert checked(base+path)==(Path('checked/site')/path).read_bytes()
print('VERIFIED gallery',base,len(gallery['rows']),[r['window'] for r in rows])
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
    page=browser.new_page(viewport=dict(width=1360,height=833))
    page.set_default_timeout(20000)
    page.on('pageerror',lambda e: print('Page error',str(e)[:250]))
    page.on('requestfailed',lambda r: print('Request',r.url[:160],r.failure))
    page.on('response',lambda r: print('Response',r.status,r.url[:160]) if r.status>=400 else None)
    if not live:
        page.goto('http://127.0.0.1:8000/research/survey/B260-160-pair.svg')
        page.wait_for_load_state('networkidle')
        emit('figure.png',page.locator('svg').first.screenshot())
    for name,width in [('aufnahmen.html',1280),('images.html',393)]:
        page.set_viewport_size(dict(width=width,height=890))
        for row in (rows[14],rows[15],rows[4],rows[5]):
            page.goto(base+name+'?image='+row['id']+'&net=1',wait_until='domcontentloaded',timeout=45000)
            expect(page.locator('#image-label')).to_contain_text(row['window'])
            try:
                expect(page.locator('#frame canvas.net-overlay')).to_be_visible(timeout=30000)
            except Exception:
                print(page.url, page.locator('#image-label').inner_text(),page.locator('.net-report').all_text_contents())
                emit('trouble.png',page.screenshot())
                raise
            link=page.locator('#log').get_attribute('href')
            assert link.startswith('https://github.com/AlexanderR1991/VENUS/blob/main/research/') and 'B260-160-' in link
            log=link.split('/blob/main/')[1]
            assert json.loads((Path('checked')/log).read_bytes())['job']=='B260-160'
            print('VERIFIED image',name,row['id'],page.locator('#image-label').inner_text(),link,flush=True)
            if live and row==rows[14] and width>1000:
                assert checked('https://raw.githubusercontent.com/AlexanderR1991/VENUS/main/'+log)==(Path('checked')/log).read_bytes()
                print('VERIFIED record on main',log)
                emit('live.png',page.locator('#frame').screenshot())
        page.goto(base+name+'?run=B260-160', wait_until='domcontentloaded')
        expect(page.locator('#result-count')).to_contain_text('16')
        print('VERIFIED latest',name,page.locator('#result-count').inner_text())
        latest = list(dict.fromkeys(r['job'] for r in gallery['rows']))[:2]
        n=sum(r['job'] in latest for r in gallery['rows'])
        page.goto(base+name+'?run=latest', wait_until='domcontentloaded')
        expect(page.locator('#result-count')).to_contain_text(str(n))
        print('VERIFIED latest two',latest,name,page.locator('#result-count').inner_text())
    browser.close()
print('VERIFIED QA complete',flush=True)
