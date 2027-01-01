"""Verify the public landing page at the project subpath with a local server."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen
from playwright.sync_api import expect, sync_playwright
from jelitto import check, display, results
from jelitto_index import catalogue
from scan_progress import OUTPUT, read, summary
from planet_context import COMPARISONS, build as planet_context
from compose_atlas import compose
sys.path.insert(0, str(Path.cwd()))
from tools.atlas_priority import files as priority_files
from scan_footprints import build as scan_footprints
from sensitivity import build as sensitivity

assert read(Path("site/media/radar/footprints.json")) == scan_footprints()
assert read(Path("site/media/radar/sensitivity.json")) == sensitivity()

for german in (True, False):
    path, composed = compose(german)
    assert path.read_text(encoding="utf-8") == composed, "Refresh with python tools/compose_atlas.py --write"

assert Path("site/media/radar/context.json").read_text(encoding="utf-8") == planet_context()
for source in map(Path, COMPARISONS):
    assert (Path("site/media/radar") / source.name).read_bytes() == source.read_bytes()
context = read(Path("site/media/radar/context.json"))
review = read(Path("research/review/visual.json"))
assert context["visual"] == review["alerts"]
assert len(context["visual"]) == review["summary"]["alerts"]
for alert in context["visual"]:
    assert alert["image"] == f'media/radar/visual/{alert["id"]}-{review["epoch"][:16]}.svg'
    assert Path("site", alert["image"]).is_file()
    assert Path("research", alert["source"]).is_file()
pairs = read(Path("site/media/radar/atla-pairs.json"))
assert {s["id"] for s in pairs["sites"]} == {"PAIR-"+s["id"] for s in read(Path("site/media/radar/crossings.json"))["sites"] if s["id"]!="PIA00201"}
assert (len(context["coast"]), len(context["direction"])) == (389, 56)

coverage = summary()
assert read(OUTPUT) == coverage, "Refresh with python tools/scan_progress.py --write"
archive = {r["id"]:r for r in context["archive"]}
assert len(archive) == 114 and not archive.keys() & {r["id"] for r in context["pyramid"]}
archive_sources = {r["source"] for r in archive.values()}
assert len(archive_sources) == 7 and not archive_sources.intersection(coverage["reports"])
assert sum(len(read(Path(path))["records"]) for path in archive_sources) == 112
assert {k for k,r in archive.items() if r["score"] >= .65} == {"LN04-L","LN04-R1","LN04-R2","N20-03"}
assert archive["LN04-R1"]["opposite"] == 0 and archive["N20-03"]["opposite"] is None

check(*results())
assert json.loads(Path("site/media/jelitto.json").read_text(encoding="utf-8")) == json.loads(json.dumps(catalogue()))

base="https://alexanderr1991.github.io/VENUS/" if "--live" in sys.argv else "http://127.0.0.1:8000/VENUS/"
assert hashlib.sha256(Path("site/media/zuhause.jpg").read_bytes()).hexdigest()=="4ce1830ffd4c74c5675d05fbd5588dee809dced9e92c3a0d822f83caa1677911"
assert Path("site/media/maxwell-montes.png").read_bytes()==Path("atlas/tiles/PIA00149-Left.png").read_bytes()

assert Path("site/media/gtdr.png").read_bytes()==Path("atlas/gtdr.png").read_bytes()
assert Path("site/VENUS-01.html").read_bytes()==Path("VENUS-01.html").read_bytes()
radar=json.loads(Path("site/media/radar/ratings.json").read_text())
crossings=json.loads(Path("site/media/radar/crossings.json").read_text(encoding="utf-8"))
cross_points=crossings["sites"]+[crossings["example"]]
assert len(crossings["sites"])==20 and len({r["id"] for r in cross_points})==21
for r in cross_points+pairs["sites"]:
    for key in ("image","rightImage"):
        if key in r:
            assert Path("site",r[key]).is_file()
lines=json.loads(Path("site/media/radar/lines.json").read_text())
lines.update(json.loads(Path("site/media/radar/beta-lines.json").read_text()))
traces=json.loads(Path("site/media/radar/beta-trace.json").read_text())
for path,content in priority_files(context).items():
    assert path.read_text(encoding="utf-8") == content, path
priorities=read(Path("site/media/radar/priorities.json"))
scale={g["key"]:g for g in priorities["scale"]}
colors={k:g["hex"] for k,g in scale.items()}
assert list(colors)==["orange","violet","blue","green","white","gray"]
assert len(priorities["scale"])==6 and colors=={g["key"]:g["hex"] for g in radar["scale"]}
ratings=priorities["records"]
assert len(radar["sites"])==14 and {r["id"] for r in radar["sites"]}==lines.keys()
assert sum(map(len,lines.values()))==46 and not lines['PIA00083']
assert ratings["radar:PIA00149"]["grade"]=="violet"
# Match insertion order before the stable grade sort, including the manual crossbar example.
sources={"radar":radar["sites"], "cross":crossings["sites"], "pair":pairs["sites"]+[crossings["example"]],
         **{k:context[k] for k in ("finding","pyramid","direction","visual")}}
by_key={kind+":"+r["id"]:r for kind,items in sources.items() for r in items}
assert len(by_key)==sum(map(len,sources.values())) and by_key.keys()==ratings.keys()
for key,entry in ratings.items():
    assert entry["grade"] in colors, key
    assert set(entry["evidence"])=={"vision","math","place","geology","reverse"}, key
    assert set(entry["evidence"].values()) <= {"support","mixed","missing","against"}, key
    for field in ("reason","geo","test"):
        assert all(entry[field][lang].strip() for lang in ("de","en")), (key,field)
assert priorities["counts"]=={g:sum(v["grade"]==g for v in ratings.values()) for g in colors}
ranked=sorted(by_key,key=lambda k:list(colors).index(ratings[k]["grade"]))
default_keys=[k for k in ranked if k.split(":")[0] in ("radar","cross","pair","finding")]
first_radar=next(k for k in default_keys if k.startswith("radar:"))
water_keys=["water:"+str(i+1) for i in range(len(read(Path("research/water/scenarios.json"))["sites"]))]
unrated=water_keys+["coast:"+row["id"] for row in context["coast"]]+["archive:"+k for k in archive]


def ranked_rows(kind):
    return [by_key[key] for key in ranked if key.startswith(kind+":")]


assert set(traces)=={"PIA00205","BETA-N","BETA-E","BETA-SE"}
for r in radar["sites"]:
    assert Path("site/media/radar",r["id"]+".webp").is_file()
    assert Path("site/media/radar",r.get("context",r["id"])+".jpg").is_file()
survey=json.loads(Path("research/water/survey.json").read_text())
assert len(survey["rows"])==389
for gel,by_region in survey["counts"].items():
    for region,groups in by_region.items():
        subset=[r for r in survey["rows"] if region=="all" or r["tile"].startswith(region+"-")]
        assert sum(v[0] for v in groups.values())==len(subset)
        for group,counts in groups.items():
            passes=[r["pass"] for r in subset if r[gel]==group]
            assert counts==[len(passes),sum(map(any,passes)),*[sum(p[i] for p in passes) for i in range(3)]]
assert survey["counts"]["310"]["all"]["coast"][:2]==[102,10]
assert survey["counts"]["310"]["all"]["inland"][:2]==[32,3]

catalogue_data = read(Path("site/media/radar/gallery.json"))
assert len(catalogue_data["rows"])==coverage["visual"]["views"]
assert len({r["window"] for r in catalogue_data["rows"]}) == coverage["visual"]["windows"]

if "--live" in sys.argv:
    for asset in [*["zawyet/"+f.name for f in sorted(Path("site/zawyet").iterdir()) if f.is_file()],
                  "plateau.html", "plateau-en.html", "book.css", "book.js", "guide.js", "tellus.css", "tellus.js",
                  "suche.html", "search.html", "journey.css", "journey.js", "stations.js",
                  "plateau-data.js", "plateau.js", "cheops.js", "zawyet.js", "nile.js", "software.js",
                  "vendor/three.module.min.js", "vendor/three-LICENSE.txt", "index.html", "en.html", "venus.css", "venus.js", "media/a3.jpg", "media/zuhause.jpg",
                  "media/maxwell-montes.png", "media/maxwell.webp", "media/globe.webp", "media/hubble.png",
                  "atlas-view.js", "atlas-view.css", "giza-scale.js", "giza-scale.css", "blind.js", "blind.css",
                  "media/radar/blind.json", "media/radar/sensitivity.json", "media/radar/footprints.json",
                  "sun-model.css", "sun-model.js", "expedition.css", "expedition.js", "maxwell.css", "maxwell.js",
                  "human-computer.html", "human-computer-en.html", "human-computer.css", "human-computer.js",
                  "media/edfu.jpg", "media/tl072.jpg", "media/dendera.jpg", "media/uln2003.jpg",
                  "research-desk.css", "research-desk.js", "media/giza-sirc.jpg", "media/giza-pleiades.jpg",
                  "planet-atlas.js", "planet-research.js", "media/radar/field-comparison.svg",
                  "media/radar/B079-016-context.jpg", "media/radar/B079-016-refine.svg",
                  *["media/radar/"+Path(path).name for path in COMPARISONS],
                  "aufnahmen.html", "images.html", "verfahren.html", "methods.html", "radar-guide.css",
                  "radar-orientation.mjs", "jpl-comparison.mjs", "midr-index.mjs", "jpl-comparison.css",
                  "media/radar/jpl/PIA00255.jpg", "media/radar/jpl/PIA00256.jpg", "media/radar/jpl/PIA00086.jpg",
                  "media/radar/jpl/PIA00234.jpg", "media/radar/jpl/PIA00093.png",
                  "radar-scale.css", "radar-scale.mjs", "specials.mjs",
                  "radar-gallery.css", "radar-gallery.js", "radar-network.mjs", "radar-reading.mjs", "media/radar/reading.json", "network-view.js", "network-view.css", "second-look.js", "media/radar/second-look.json", "media/radar/forecast.json", "radar-methods.js", "radar-methods.css",
                  "media/radar/gallery.json", catalogue_data["rows"][0]["image"],
                  "media/radar/context.json", "media/radar/atla-pairs.json", "media/radar/priorities.json",
                  "water-model.js", "water-native.js", "media/gtdr-v2/manifest.json", "planet.js", "planet.css", "media/coast.png", "media/gtdr.png", "media/ocean.png",
                  "radar-lab.html", "radar-lab.css", "radar-lab.mjs", "terrain-model.mjs", "terrain-view.mjs", "terrain-section.mjs", "section-view.mjs", "catalog-terrain.mjs",
                  "media/radar/echo-fields.json",
                  "solar.js", "solar.css", "jelitto.html", "jelitto-en.html",
                  "jelitto.css", "jelitto.js", "media/hamburg.svg", "media/jelitto.json",
                  "VENUS-01.html", "media/radar/ratings.json", "media/radar/lines.json",
                  "media/beta-verlauf.png", "media/radar/beta-lines.json","media/radar/beta-trace.json",
                  "media/radar/BETA-N.webp","media/radar/BETA-E.webp","media/radar/BETA-SE.webp",
                  "media/radar/scan-progress.json", "media/radar/crossings.json", "media/radar/crossings/PIA00147-B3-external.png",
                  "media/radar/PIA00201.png", "media/radar/crossings/PIA00083-Right.png"]:
        expected = Path("site", asset).read_bytes()
        with urlopen(base + asset, timeout=20) as response:
            assert response.status == 200 and response.read(len(expected) + 1) == expected, asset
        print("Verified", asset, len(expected))

def check_gallery(p, w, lang):
    de = lang == "index"
    methods, gallery = ("verfahren.html","aufnahmen.html") if de else ("methods.html","images.html")
    rows = catalogue_data["rows"]
    batches = [b for b in catalogue_data["batches"] if b["job"]!="legacy"][:2]
    assert p.goto(base+methods).ok
    expect(p.locator("[data-count=views]")).to_have_text(p.evaluate("n=>n.toLocaleString(document.documentElement.lang)",len(rows)))
    for key, n in priorities["counts"].items():
        expect(p.locator(f'[data-grade="{key}"] .grade-count')).to_have_text(p.evaluate("n=>n.toLocaleString(document.documentElement.lang)",n))
    expect(p.locator("#field-grade")).to_contain_text(scale[ratings["direction:PIA00149-A3"]["grade"]]["de" if de else "en"])
    for section in ("#maxwell","#jeanne"):
        group=p.locator(section)
        group.locator("img").evaluate("img=>img.decode()")
        toggle=group.locator("button")
        toggle.click()
        expect(group.locator("svg")).to_be_hidden()
        toggle.click()
        expect(group.locator("svg")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    expect(p.locator("#prediction")).to_be_visible()
    for i, count in enumerate([9, 6, 6, 1]):
        p.locator("#position button").nth(i).click()
        expect(p.locator("#hit-count")).to_have_text(f"{count} / 9")
    p.locator("#marks").click()
    expect(p.locator("#marks")).to_have_attribute("aria-pressed", "false")
    scenes = set()
    for i in range(4):
        p.locator("#scenario button").nth(i).click()
        scenes.add(p.locator("#simulated").evaluate("canvas => canvas.toDataURL()"))
    assert len(scenes) == 4
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    expect(p.locator("#to-gallery")).to_have_attribute("href",gallery)
    p.locator("#to-gallery").click()
    expect(p.locator("#jpl > select option")).to_have_count(10)
    p.locator("#jpl summary").click()
    p.locator("#jpl > select").select_option(index=3)
    expect(p.locator("#jpl .jpl-grid a").first).to_contain_text("PIA00234")
    assert "jpl=4" in p.locator("#language").get_attribute("href")
    p.reload()
    expect(p.locator("#jpl .jpl-grid a").first).to_contain_text("PIA00234")
    p.locator("#jpl .jpl-grid img").evaluate_all("imgs=>Promise.all(imgs.map(img=>img.decode()))")
    expect(p.locator("#jpl .jpl-mark")).to_be_visible()
    expect(p.locator("#jpl .jpl-grid .radar-scale")).to_have_count(2)
    expect(p.locator("#jpl .jpl-grid .radar-scale").first).to_contain_text("px")
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#jpl summary").click()
    expect(p.locator("#language")).to_have_attribute("href","images.html" if de else "aufnahmen.html")
    cards=p.locator("#pictures > li")
    expect(cards).to_have_count(len(rows))
    assert cards.evaluate_all("a=>a.map(x=>x.dataset.id)")==[r["id"] for r in rows]
    assert cards.evaluate_all("a=>a.map(x=>x.dataset.grade)")==[r["grade"] or "gray" for r in rows]
    # Check every thumbnail against the underlying grid, including nonstandard widths.
    expect(cards.locator(".radar-scale")).to_have_count(len(rows))
    gyros=cards.locator(".radar-gyro")
    expect(gyros).to_have_count(len(rows))
    assert gyros.evaluate_all("a=>a.map(e=>e.dataset.look)")==[r["side"] for r in rows]
    assert gyros.evaluate_all("""all=>all.every(e=>{
        const ring=e.parentElement.querySelector('.ring')
        if(!ring) return true
        const a=e.getBoundingClientRect(), b=ring.getBoundingClientRect()
        return a.right<=b.left || b.right<=a.left || a.bottom<=b.top || b.bottom<=a.top
    })""")
    expect(p.locator("#jpl .radar-gyro")).to_have_count(0)
    spans=cards.locator(".radar-scale").evaluate_all("""bars=>bars.map(b=>
        100*parseFloat(b.textContent)/parseFloat(b.style.width))""")
    assert all(abs(n-.075*r["shape"][1])<.01 for n,r in zip(spans,rows,strict=True))
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    extra=next((r for r in rows if r.get("second",{}).get("point")),None)
    if extra:
        p.locator(f'li[data-id="{extra["id"]}"] button').click()
        p.locator(".second summary").click()
        expect(p.locator(".second")).to_contain_text(extra["second"]["note"])
        expect(p.locator(".ring.secondary")).to_be_visible()
        p.keyboard.press("Escape")
    # The local file stays in a blob URL and is discarded without touching the catalogue.
    p.locator("#network summary").click()
    p.locator("#net-file").set_input_files("site/media/radar/PIA00242.png")
    expect(p.locator("#net-comparison canvas.net-overlay")).to_be_visible()
    expect(p.locator("#net-comparison .radar-scale")).to_contain_text("px")
    assert p.locator("#net-reference").get_attribute("src").startswith("blob:")
    p.locator("#net-clear").click()
    expect(p.locator("#net-comparison")).to_be_hidden()
    assert not p.locator("#net-reference").get_attribute("src")
    p.locator("#network summary").click()
    p.locator("#run").select_option("latest")
    expect(cards).to_have_count(sum(b["views"] for b in batches))
    p.locator("#flagged").check()
    expect(cards).to_have_count(sum(b["alerts"] for b in batches))
    p.locator("#flagged").uncheck()
    p.locator("#run").select_option("all")
    p.locator("#flagged").check()
    expect(cards).to_have_count(review["summary"]["alerts"])
    p.locator("#flagged").uncheck()
    p.locator("[data-key=violet]").click()
    expect(cards).to_have_count(sum(r["grade"]=="violet" for r in rows))
    p.locator("[data-key=all]").click()
    colours = ["orange", "violet", "blue", "green", "white", "gray"]
    assert list(scale) == colours
    for order, reverse in (("rank", False), ("rank-reverse", True)):
        p.locator("#order").select_option(order)
        expected = sorted(rows, key=lambda r: colours.index(r["grade"] or "gray"), reverse=reverse)
        assert cards.evaluate_all("a=>a.map(x=>x.dataset.id)") == [r["id"] for r in expected]
    assert p.locator("#language").get_attribute("href").endswith("?sort=rank-reverse")
    p.reload()
    expect(p.locator("#order")).to_have_value("rank-reverse")
    p.locator("#order").select_option("new")
    assert cards.evaluate_all("a=>a.map(x=>x.dataset.id)") == [r["id"] for r in rows]
    sides={(r["window"],r["side"]):r for r in rows}
    left=next(r for r in rows if r["side"]=="Left" and (r["window"],"Right") in sides
              and sides[r["window"],"Right"]["grade"]!=r["grade"])
    right=sides[left["window"],"Right"]
    p.locator("#query").fill(left["window"])
    expect(cards).to_have_count(2)
    cards.first.locator("img").evaluate("img=>img.decode()")
    cards.first.locator("button").click()
    expect(p.locator("#viewer")).to_be_visible()
    surface=p.locator("#catalog-surface")
    if w in (1366, 320, 1280):
        expect(surface).to_have_attribute("data-image",left["id"],timeout=30000)
        expect(surface).to_be_visible()
        expect(p.locator("#frame")).to_be_hidden()
        expect(p.locator("#view-relief")).to_contain_text("1×")
        meter=p.locator(".terrain-meter")
        expect(meter).to_contain_text("52°")
        surface.press("ArrowRight")
        surface.press("ArrowUp")
        expect(meter).to_contain_text("57°")
        expect(surface).to_have_attribute("data-image",left["id"])
        bounds=surface.bounding_box()
        x,y=bounds["x"]+bounds["width"]*.45,bounds["y"]+bounds["height"]*.4
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x+36,y+36,steps=4)
        p.mouse.up()
        expect(meter).not_to_contain_text("57°")
        angle=meter.inner_text()
        p.locator("#view-relief").click()
        expect(p.locator("#view-relief")).to_contain_text("6×")
        p.locator("#switch-image button").nth(1).click()
        expect(surface).to_have_attribute("data-image",right["id"],timeout=30000)
        expect(meter).to_have_text(angle)
        expect(p.locator("#view-relief")).to_contain_text("6×")
        p.locator("#view-reset").click()
        expect(meter).to_contain_text("52°")
        p.locator("#view-flat").click()
        expect(p.locator("#frame img")).to_be_visible()
        expect(surface).to_be_hidden()
        p.locator("#view-3d").click()
        expect(surface).to_have_attribute("data-image",right["id"],timeout=30000)
        p.locator("#switch-image button").first.click()
        expect(surface).to_have_attribute("data-image",left["id"],timeout=30000)
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
        print("Catalogue terrain, pointer, keys and opposite look verified",w,lang)
    jpl = p.locator("#viewer .jpl-comparison")
    jpl.locator("summary").click()
    expect(jpl.locator(".jpl-mark")).to_be_visible()
    expect(jpl.locator(".jpl-actions select")).to_be_visible()
    assert jpl.locator("a[href*='pds-geosciences']").get_attribute("href").endswith("_brw.jpg")
    assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
    jpl.locator("summary").click()
    net = p.locator("#viewer .net-toggle")
    expect(net).to_have_attribute("aria-pressed","false")
    net.click()
    expect(surface).to_be_hidden()
    for i, row in ((0,left),(1,right),(0,left)):
        p.locator("#switch-image button").nth(i).click()
        expect(p.locator("#frame img")).to_have_attribute("src",row["image"])
        p.locator("#frame img").evaluate("img=>img.decode()")
        expect(p.locator("#explanation .original")).to_have_text(row["note"])
        drawing = p.locator("#frame .net-overlay")
        expect(drawing).to_be_visible()
        assert drawing.evaluate("c=>c.width===c.parentNode.querySelector('img').naturalWidth*2")
        expect(p.locator("#viewer .net-result")).to_contain_text("Knoten" if de else "Junctions")
        expect(p.locator("#related details")).to_have_count(len(row["keys"]))
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
    p.locator("#viewer .net-scale").click()
    assert drawing.evaluate("c=>Math.abs(c.width-c.parentNode.querySelector('img').naturalWidth)<=1")
    net.click()
    expect(drawing).to_have_count(0)
    p.keyboard.press("ArrowRight")
    expect(p.locator("#frame img")).to_have_attribute("src", right["image"])
    p.keyboard.press("Escape")
    expect(p.locator("#viewer")).to_be_hidden()
    if w in (1366, 320, 1280):
        assert p.goto(base+gallery+"?image=c15b9d8bca3f846f&net=1").ok
        expect(p.locator("#frame .net-overlay")).to_be_visible()
        expect(surface).to_be_hidden()
        assert "net=1" in p.url and "net=1" in p.locator("#language").get_attribute("href")
        expect(p.locator("#viewer .net-result")).to_contain_text("608 × 405")
        net.click()
        assert "net=1" not in p.url
        p.keyboard.press("Escape")
    if w in (1366, 320, 1280):
        # The editorial collection is independent of evidence, ordering and other looks.
        assert p.goto(base+gallery+"?category=special").ok
        expect(p.locator('[data-key="special"]')).to_have_attribute("aria-pressed","true")
        expect(p.locator(".special-intro")).to_contain_text("Besonderheiten" if de else "Curiosities")
        crescent=p.locator('li[data-id="63fb1bbd61520c77"]')
        expect(crescent).to_have_attribute("data-grade","white")
        crescent.locator("button").click()
        expect(p.locator("#viewer .special-note h3")).to_have_text("Die Sichel" if de else "The crescent")
        assert "category=special&image=63fb1bbd61520c77" in p.locator("#language").get_attribute("href")
        bars=p.locator("#frame .radar-scale")
        expect(bars).to_have_text("20 km")
        p.locator("#switch-image button").last.click()
        expect(bars).to_have_text(["5 km"])
        p.keyboard.press("Escape")
        diagonal=next(r for r in rows if r["id"]=="bcbb4743750d10fc")
        assert diagonal["grade"]=="blue" and ratings[diagonal["atlas"]]["automaticGrade"]=="white"
        assert p.goto(base+gallery+"?colour=blue&image="+diagonal["id"]).ok
        expect(surface).to_have_attribute("data-image",diagonal["id"],timeout=30000)
        p.locator("#switch-image button").last.click()
        expect(surface).to_be_hidden()
        expect(p.locator("#frame .distance-label")).to_have_text("≈ 19,5 km" if de else "≈ 19.5 km")
        expect(p.locator("#frame .distance-line circle")).to_have_count(2)
        gyro=p.locator("#frame .radar-gyro")
        expect(gyro).to_have_attribute("data-look","Left")
        # Decode the rendered SVG, including the orientation on the southern hemisphere.
        picture=gyro.evaluate("""async e=>{
            const url=getComputedStyle(e).backgroundImage.slice(5,-2)
            const img=new Image()
            img.src=url
            await img.decode()
            return decodeURIComponent(url)
        }""")
        assert "scale(1 1)" in picture and "NaN" not in picture
        p.locator("#gyro-toggle").click()
        expect(gyro).to_be_hidden()
        p.locator("#gyro-toggle").click()
        expect(gyro).to_be_visible()
        expect(bars).to_have_text("20 km")
        assert bars.evaluate("""e=>{const r=e.getBoundingClientRect(),b=e.parentElement.getBoundingClientRect();
            return Math.abs(r.width-b.width*20/115.2)<1 && r.left-b.left<15 && b.bottom-r.bottom<15}""")
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
        switches=p.locator("#switch-image button")
        switches.nth(1).click()
        expect(p.locator("#frame .distance-line")).to_have_count(0)
        expect(p.locator("#frame img")).to_have_attribute("src",sides[("V260-161","Right")]["image"])
        expect(gyro).to_have_attribute("data-look","Right")
        reverse=gyro.evaluate("e=>decodeURIComponent(getComputedStyle(e).backgroundImage.slice(5,-2))")
        assert reverse==picture.replace("scale(1 1)", "scale(-1 1)")
        expect(bars).to_have_text("20 km")
        switches.nth(2).click()
        expect(bars).to_have_text(["5 km","5 km"])
        assert gyro.evaluate_all("a=>a.map(e=>e.dataset.look)")==["Left","Right"]
        assert bars.first.evaluate("e=>Math.abs(e.offsetWidth-e.parentElement.clientWidth/9)<1")
        p.keyboard.press("Escape")
        if w==1366:
            # Both windows have opposite looks, but only the second crop has terrain on the right.
            for code, count in (("0ac11bdb",1),("2aa4c54e",2)):
                row=next(r for r in rows if r["id"].startswith(code))
                assert p.goto(base+gallery+"?image="+row["id"]).ok
                p.locator("#switch-image button").nth(2).click()
                p.locator("#frame img").evaluate("img=>img.decode()")
                expect(bars).to_have_count(count)
                expect(gyro).to_have_count(count)
                p.keyboard.press("Escape")
        # The manual high-priority field uses the whole preview, not the clipped detail pair.
        field = next(r for r in rows if r["id"] == "7c262083c1af71c7")
        assert field["grade"] == "blue" and ratings[field["atlas"]]["automaticGrade"] == "green"
        assert p.goto(base+gallery+"?colour=blue&image="+field["id"]).ok
        expect(surface).to_have_attribute("data-image",field["id"],timeout=30000)
        # A centre-only zoom would lose the upper-left field and its blue outline.
        for _ in range(5):
            p.locator("#view-in").click()
        expect(p.locator("#view-in")).to_be_disabled()
        assert surface.evaluate("""canvas=>{
            const rgba=canvas.getContext("2d").getImageData(0,0,canvas.width,canvas.height).data
            let blue=0
            for(let i=0;i<rgba.length;i+=4)
              if(rgba[i+3] && rgba[i+2]>220 && rgba[i+2]-rgba[i]>85 && rgba[i+1]>175) blue++
            return blue>12
        }""")
        p.locator("#switch-image button").last.click()
        crop = p.locator("#frame .metric-crop")
        expect(crop).to_be_visible()
        expect(crop.locator("img")).to_have_attribute("src", field["image"])
        expect(crop.locator(".radar-scale")).to_have_text("5 km")
        expect(gyro).to_be_visible()
        assert crop.locator("img").evaluate("async img=>{await img.decode();return [img.naturalWidth,img.naturalHeight]}") == [608,304]
        labels = ["≈ 11.9 km", "≈ 4.0 km", "≈ 11.4 km", "≈ 4.8 km"]
        expect(crop.locator("text")).to_have_text([s.replace(".", ",") if de else s for s in labels])
        assert crop.evaluate("""c=>{const b=c.getBoundingClientRect();return [...c.querySelectorAll('text')].every(t=>{
            const r=t.getBoundingClientRect();return r.width>0 && r.left>=b.left && r.right<=b.right && r.top>=b.top && r.bottom<=b.bottom})}""")
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
        switches=p.locator("#switch-image button")
        switches.first.click()
        expect(p.locator("#frame .photo img")).to_have_attribute("src",field["image"])
        switches.nth(1).click()
        expect(p.locator("#frame img")).to_have_attribute("src",field["detail"])
        switches.last.click()
        expect(crop).to_be_visible()
        p.locator("#view-3d").click()
        expect(surface).to_have_attribute("data-image",field["id"],timeout=30000)
        expect(crop).to_have_count(0)
        p.keyboard.press("Escape")
    if w in (1366, 320, 1280):
        report = read(Path("site/media/radar/reading.json"))
        groups = list(report["groups"])
        assert p.goto(base+gallery+"?sort=echo&image=7c262083c1af71c7").ok
        expect(p.locator("#order")).to_have_value("echo")
        ranks = [groups.index(report["rows"][r["id"]]["group"]) for r in rows]
        expected = [r["id"] for _,r in sorted(zip(ranks,rows), key=lambda x:x[0])]
        assert cards.evaluate_all("a=>a.map(x=>x.dataset.id)") == expected
        echo = p.locator(".echo-reading")
        expect(echo.locator(".echo-heights span")).to_have_count(9)
        expect(echo.locator(".echo-edges strong")).to_have_count(4)
        expect(echo.locator(".echo-edges p")).to_have_count(8)
        expect(echo.locator(".echo-tile text").filter(has_text="2 km")).to_have_count(1)
        expect(echo.locator(".echo-tile")).to_have_count(1)
        expect(echo.locator(".echo-chart")).to_be_visible()
        assert "sort=echo" in p.locator("#language").get_attribute("href")
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
        assert p.goto(base+gallery+"?sort=echo&image=bd9a5b1896ae34ff").ok
        expect(echo.locator(".echo-tile")).to_have_count(2)
        expect(echo.locator(".echo-chart svg path")).to_have_count(5)
        assert p.locator("#viewer-body").evaluate("e=>e.scrollWidth<=e.clientWidth")
        p.keyboard.press("Escape")
    # The direct entry from the explorer must preserve chronology and the chosen look.
    history = read(Path("research/review/runs/gallery/index.json"))["oldestFirst"]
    last = [job for job in reversed(history) if job != "legacy"][:2]
    assert [b["job"] for b in batches] == last and len(set(last)) == len(last)
    if last:
        expected = [r for r in rows if r["job"] in last]
        assert p.goto(base+gallery+"?run=latest").ok
        expect(p.locator("#run")).to_have_value("latest")
        expect(cards).to_have_count(len(expected))
        assert cards.evaluate_all("a=>a.map(x=>x.dataset.id)") == [r["id"] for r in expected]
        for job in last:
            group = [r for r in expected if r["job"] == job]
            if not Path(f"research/survey/{job}-second.json").is_file():
                assert all("second" not in r for r in group)
            if not group:
                continue
            target = next((r for r in group if r.get("detail")), group[0])
            assert p.goto(base+gallery+"?run="+job+"&image="+target["id"]).ok
            expect(p.locator("#run")).to_have_value(job)
            expect(cards).to_have_count(len(group))
            expect(p.locator("#explanation .second")).to_have_count(int("second" in target))
            expect(p.locator("#viewer")).to_be_visible()
            expect(p.locator("#frame img")).to_have_attribute("src",target["image"])
            p.locator("#frame img").evaluate("img=>img.decode()")
            expect(p.locator("#explanation .original")).to_have_text(target["note"])
            assert p.locator("#explanation .lab-link").get_attribute("href").endswith("&image="+target["id"])
            expect(p.locator("#related details")).to_have_count(len(target["keys"]))
            p.keyboard.press("Escape")
    # Both readings refer to the same catalogue rows, including unflagged images.
    for batch in ("B078-232", "B079-008", "B079-016", "B219-160", "B233-136", "B187-296", "B151-320", "B194-104", "B161-232", "B180-048", "B137-040", "B166-280"):
        second = read(Path(f"research/survey/{batch}-second.json"))
        for rec in second["records"]:
            for note in rec["views"].values():
                row, = [r for r in rows if r["id"] == note["sha256"][:16]]
                assert row["second"]["note"] == note["observation"]["note"]
                assert row["second"]["source"] == f"research/survey/{batch}-second.json"
                assert row["second"].get("point") == ([note["observation"][k] for k in ("x", "y")]
                                                       if "followUp" in note and note["check"]["centreValid"] else None)
    if w in (1366, 390, 768):
        assert p.goto(base+gallery+"#second-look").ok
        panel=p.locator("#second-look")
        detail=read(Path("site/media/radar/second-look.json"))
        counts=detail["summary"]
        group, crop = (panel.locator("select").nth(i) for i in (0,1))
        expect(crop.locator("option")).to_have_count(counts["stable"])
        expect(panel.locator(".look-readout")).to_contain_text("A3")
        preview=panel.locator(".look-result .photo")
        expect(preview.locator(".radar-scale")).to_have_text("20 km")
        preview.click()
        expect(preview.locator(".radar-scale")).to_have_text("5 km")
        expect(preview.locator(".radar-gyro")).to_be_visible()
        preview.click()
        expect(preview.locator(".radar-scale")).to_have_text("20 km")
        repeated=panel.locator(".look-repeat")
        expect(repeated).to_have_count(0)
        # A focus near the centre moves to the top right when enlarged.
        crop.select_option(label="PIA00205 · L · 0, 0")
        preview.click()
        expect(preview.locator(".radar-gyro.gyro-left")).to_be_visible()
        assert preview.evaluate("""e=>e.querySelector('.radar-gyro').getBoundingClientRect().right <
            e.querySelector('.look-focus').getBoundingClientRect().left""")
        preview.click()
        expect(preview.locator(".radar-gyro.gyro-left")).to_have_count(0)
        crop.select_option(label="V079-010 · L · 1152, 0")
        expect(repeated).to_contain_text("48 × 48")
        first=panel.locator(".look-focus").get_attribute("style")
        crop.select_option(label="V079-010 · L · 1152, 192")
        expect(repeated).to_contain_text("2-mal" if de else "2 times")
        expect(panel.locator(".look-focus")).to_have_attribute("style",first)
        # A direction and a texture selection in V079-021 use the very same square.
        crop.select_option(label="V079-021 · L · 1152, 0")
        expect(repeated).to_contain_text("2-mal" if de else "2 times")
        shared = panel.locator(".look-focus").get_attribute("style")
        group.select_option("both")
        expect(crop.locator("option")).to_have_count(counts["bothNine"])
        expect(panel.locator("strong")).to_contain_text("9/9")
        panel.locator(".look-links button").click()
        expect(panel.locator(".look-links button")).to_have_attribute("aria-pressed","true")
        group.select_option("unusual")
        expect(crop.locator("option")).to_have_count(counts["unusual"])
        crop.select_option(label="V079-021 · L · 1152, 0")
        expect(repeated).to_contain_text("2-mal" if de else "2 times")
        expect(panel.locator(".look-focus")).to_have_attribute("style", shared)
        # A patch can share its origin with another test. Restore its kind, look and gallery filters.
        item=next(i for i in detail["items"] if i["kind"]=="unusual" and i["id"]=="V079-021")
        target=sides[item["id"],item["look"]]
        key=".".join(str(item[k]) for k in ("id","look","x","y","kind"))
        assert p.goto(base+gallery+"?run="+target["job"]+"&patch="+key).ok
        expect(group).to_have_value("unusual")
        expect(crop.locator("option:checked")).to_have_text(
            f'{item["id"]} · {item["look"][0]} · {item["x"]}, {item["y"]}')
        expect(panel.locator(".look-result img")).to_have_attribute("src",target["image"])
        other="Right" if item["look"]=="Left" else "Left"
        expect(panel.locator(".look-links button")).to_have_count(int((item["id"],other) in sides))
        direct=panel.locator(".patch-link")
        expect(direct).to_have_text("Link zum Ausschnitt" if de else "Link to patch")
        p.locator("#run").select_option("latest")
        suffix="?run=latest&patch="+key+"#second-look"
        expect(direct).to_have_attribute("href",suffix)
        expect(p.locator("#language")).to_have_attribute("href",("images.html" if de else "aufnahmen.html")+suffix)
        assert p.evaluate("document.documentElement.scrollWidth")<=w
    print("Radar methods and gallery", lang, w, len(rows), flush=True)


def check_scan_progress(p, w, lang):
    for dest in (("verfahren.html", "aufnahmen.html") if lang=="index" else ("methods.html", "images.html")):
        expect(p.locator(f'.atlas-links a[href="{dest}"]')).to_be_visible()
    expect(p.locator("#gallery-count")).to_have_text(p.evaluate("n=>n.toLocaleString(document.documentElement.lang)",coverage["visual"]["views"]))
    panel = p.locator("#scan-progress")
    track = panel.get_by_role("progressbar")
    expect(track).to_be_visible()
    percent = coverage["percent"]
    assert float(track.get_attribute("aria-valuenow")) == percent
    value = f"{percent:.4f}"
    area = f"{coverage['areaKm2']:,}"
    if lang == "index":
        value, area = value.replace(".", ","), area.replace(",", ".")
    expect(panel.locator("#scan-percent")).to_have_text(value + (" %" if lang=="index" else "%"))
    expect(panel.locator("#scan-area")).to_contain_text(area)
    assert abs(track.locator("span").bounding_box()["width"] / track.bounding_box()["width"] - percent/100) < .001
    panel.locator("summary").click()
    expect(panel.locator("#scan-count")).to_be_visible()
    assert int("".join(c for c in panel.locator("#scan-count").inner_text() if c.isdigit())) == coverage["windows"]
    zoom = panel.locator("#scan-zoom > div")
    if percent < 1:
        expect(zoom).to_be_visible()
        assert abs(zoom.locator("span").bounding_box()["width"] / zoom.bounding_box()["width"] - percent) < .001
    else:
        expect(zoom).to_be_hidden()
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    panel.locator("summary").click()
    print("Scan progress", lang, w, percent, area, coverage["windows"])


def check_radar_water(p, lang):
    water=p.locator(".orbital #water-depth")
    assert water.is_visible() and water.is_enabled()
    assert water.evaluate("e=>[e.type,e.min,e.max,e.step,e.value]")==["range","0","11000","10","0"]
    water.fill("310")
    expect(p.locator("#depth")).to_have_text("310 m")
    expect(p.locator("#water-cover")).to_contain_text("58,8" if lang=="index" else "58.8")
    # Check that the canvas itself flooded, not just its numeric readout.
    p.wait_for_function("""() => {
        const c=document.querySelector('#ocean');
        const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
        let blue=0;
        for(let i=0;i<data.length;i+=64) if(data[i+2]>data[i]+40) blue++;
        return blue>0.05*data.length/64;
    }""")
    assert p.locator(".atlas-pin[aria-pressed=true]:visible").get_attribute("data-key")=="radar:PIA00083"
    assert p.locator("#radar-image").get_attribute("src").endswith("PIA00083.webp")
    # Switching units must not round the physical waterline or mutate a shared layer.
    p.locator("#mode-level").click()
    expect(water).to_have_value("832")
    expect(p.locator("#depth")).to_have_text("310 m")
    p.locator("#mode-layer").click()
    expect(water).to_have_value("310")
    water.fill("700")
    expect(p.locator("#waterline")).to_have_text("+1385 m")
    water.fill("11000")
    expect(p.locator("#waterline")).to_have_text("+11884 m")
    expect(p.locator("#water-cover")).to_contain_text("100")
    p.locator("#mode-level").click()
    p.locator("#water-start").click()
    expect(p.locator("#mode-level")).to_have_attribute("aria-pressed","true")
    expect(water).to_have_value("-2885")
    water.fill("-246")
    expect(p.locator("#water-cover")).to_contain_text("4,6" if lang=="index" else "4.6")
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert p.locator(".tide-track button").evaluate_all("bs=>bs.every(b=>b.scrollWidth <= b.clientWidth+1)")
    if p.viewport_size["width"]==1366:
        p.locator("#native-grid").click()
        expect(p.locator("#grid-status")).to_contain_text("4,64 km",timeout=90000)
        expect(water).to_have_attribute("min","-2951")
        expect(water).to_have_value("-246")
        p.locator("[data-gel='310']").click()
        expect(p.locator("#waterline")).to_have_text("+829 m")
        expect(p.locator("#water-cover")).to_contain_text("58,7")
        water.fill("10800")
        expect(p.locator("#summit-position")).to_contain_text("64,97° N")
        p.locator("#summit-step").click()
        expect(water).to_have_value("11687")
        expect(p.locator("#water-cover")).to_contain_text(">99,9")
        peak = p.locator("#summit-view")
        centre = "c => [...c.getContext('2d').getImageData(72,72,1,1).data]"
        red, _, blue, _ = peak.evaluate(centre)
        assert red > blue
        p.locator("#summit-step").click()
        red, _, blue, _ = peak.evaluate(centre)
        assert red < blue
        expect(p.locator("#water-cover")).to_contain_text("100")
        expect(p.locator("#summit-gap")).to_contain_text("1 m")
        p.locator("#share-view").click()
        address = p.locator("#share-status input").input_value()
        assert "niveau=11688" in address and "gtdr=8192" in address and "regler=niveau" in address
        print("GTDR native last summit",p.locator("#depth").inner_text(),address)
        restored = p.context.browser.new_page(viewport={"width":390,"height":850},reduced_motion="reduce")
        try:
            assert restored.goto(address).ok
            expect(restored.locator("#grid-status")).to_contain_text("4,64 km",timeout=90000)
            expect(restored.locator("#water-depth")).to_have_value("11688")
            expect(restored.locator("#summit-gap")).to_contain_text("1 m")
            assert restored.evaluate("document.documentElement.scrollWidth <= innerWidth")
        finally:
            restored.close()
        p.locator("#native-grid").click()
        expect(water).to_have_attribute("min","-2885")
    p.locator("#default-view").click()
    expect(water).to_have_value("0")
    water.fill("340")

def open_list(p):
    for selector in ("#layers", "#catalogue-list"):
        if not p.locator(selector).evaluate("e=>e.open"):
            p.locator(selector+" > summary").click()


def choose(p,key):
    open_list(p)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    expect(p.locator("#selection")).to_have_attribute("data-key",key)


def total_on_map(p):
    return p.locator(".atlas-pin").evaluate_all("els=>els.reduce((s,e)=>s+Number(e.dataset.count),0)")


def check_priority(p, key, reveal=False):
    expect(p.locator("#selection")).to_have_attribute("data-key", key)
    badge = p.locator("#record-grade")
    if key in unrated:
        assert badge.get_attribute("data-grade") is None
        expect(p.locator("#priority")).to_be_hidden()
        return
    lang = p.locator("html").get_attribute("lang")
    entry = ratings[key]
    grade = entry["grade"]
    expect(badge).to_have_attribute("data-grade", grade)
    prefix = "Prüfpriorität" if lang=="de" else "Review priority"
    expect(badge).to_have_text(" · ".join((prefix, scale[grade][lang], scale[grade]["title_"+lang])))
    assert badge.evaluate("e=>e.style.getPropertyValue('--dot')")==colors[grade]
    rgb = tuple(bytes.fromhex(colors[grade][1:]))
    expect(badge).to_have_css("color", f"rgb{rgb}")
    expect(p.locator("#priority-reason")).to_be_visible()
    if key.startswith(("finding:", "visual:")):
        expect(p.locator("#priority-status")).to_be_visible()
    else:
        expect(p.locator("#priority-status")).to_be_hidden()
    for field in ("reason","geo","test"):
        expect(p.locator("#priority-"+field)).to_have_text(entry[field][lang])
    states = p.locator("#priority-evidence > div").evaluate_all(
        "els=>els.map(e=>[e.dataset.dimension,e.dataset.state])")
    assert len(states)==5 and dict(states)==entry["evidence"], key
    if reveal:
        toggle = p.locator("#priority-details summary")
        expect(toggle).to_have_text("Warum diese Farbe?" if lang=="de" else "Why this colour?")
        toggle.click()
        labels = (["KI-Sichtprüfung","Mathematik","Räumliche Passung","Geologie","Gegenblick"] if lang=="de"
                  else ["AI image review","Mathematics","Spatial fit","Geology","Opposite look"])
        expect(p.locator("#priority-evidence dt")).to_have_text(labels)
        expect(p.locator("#priority-geo")).to_be_visible()
        expect(p.locator("#priority-test")).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        toggle.click()
        expect(p.locator("#priority-test")).to_be_hidden()


def check_catalogue(p, keys):
    expected = []
    for key in keys:
        grade = ratings[key]["grade"] if key in ratings else None
        expected.append([key,grade,colors.get(grade,"var(--aqua)")])
    actual = p.locator(".atlas-result").evaluate_all(
        "els=>els.map(e=>[e.dataset.key,e.dataset.grade??null,e.style.getPropertyValue('--dot')])")
    assert actual==expected, "Wrong priority order, grade or colour"
    lang = p.locator("html").get_attribute("lang")
    counts = p.locator("#grade-filters button").evaluate_all(
        "els=>els.map(e=>[e.dataset.grade,e.title,e.style.getPropertyValue('--dot'),Number(e.querySelector('b').textContent)])")
    assert counts==[[g,scale[g]["title_"+lang],colors[g],sum(row[1]==g for row in expected)] for g in colors]


def check_filters(p,w):
    if first_radar!="radar:PIA00149":
        choose(p,"radar:PIA00149")
    open_list(p)
    shown = p.locator('#series [value=finding]')
    expect(shown).to_be_checked()
    check_catalogue(p, default_keys)
    check_priority(p,"radar:PIA00149",reveal=True)
    shown.uncheck()
    expected = [k for k in default_keys if not k.startswith("finding:")]
    check_catalogue(p, expected)
    assert p.locator("#radar-field").inner_text()=="A3"
    p.locator("#flat-view").click()
    assert total_on_map(p)==len(expected)
    p.locator('#grade-filters [data-grade=gray]').click()
    assert total_on_map(p)==sum(ratings[k]["grade"]!="gray" for k in expected)
    p.locator("#no-colours").click()
    expect(p.locator("#no-results")).to_be_visible()
    assert total_on_map(p)==0
    p.locator('#grade-filters [data-grade=violet]').click()
    violet = [k for k in expected if ratings[k]["grade"]=="violet"]
    assert total_on_map(p)==len(violet)
    p.locator('.atlas-result[data-key="radar:PIA00149"] input').uncheck()
    assert total_on_map(p)==len(violet)-1
    others = [k for k in violet if k!="radar:PIA00149"]
    if others:
        expect(p.locator("#selection")).to_have_attribute("data-key",others[0])
    else:
        expect(p.locator("#no-results")).to_be_visible()
        p.locator("#show-all").click()
    p.locator("#hide-all").click()
    assert total_on_map(p)==0
    p.locator("#show-all").click()
    p.locator("#all-colours").click()
    p.locator('#series [value=radar]').uncheck()
    assert total_on_map(p)==len(expected)-len(radar["sites"])
    p.locator('#series [value=radar]').check()
    p.locator("#atlas-search").fill("Maxwell")
    assert 0<total_on_map(p)<len(expected)
    assert all("Maxwell" in s for s in p.locator(".atlas-result button").all_text_contents())
    p.locator("#clear-filters").click()
    expect(shown).to_be_checked()
    assert total_on_map(p)==len(default_keys)
    assert p.locator(".atlas-pin.has-finding").count()>0
    p.locator(".atlas-pin").first.click()
    assert p.locator("#flat-view").get_attribute("aria-pressed")=="true"
    p.locator("#next").click()
    p.locator("#previous").click()
    p.locator("#globe-view").click()
    choose(p,"radar:PIA00149")
    expect(p.locator("#nearby-pick")).to_be_visible()
    p.select_option("#nearby-pick","cross:PIA00149")
    expect(p.locator("#cross-panel")).to_be_visible()
    check_priority(p,"cross:PIA00149")
    choose(p,"radar:PIA00242")
    assert p.evaluate("document.documentElement.scrollWidth")<=w


def check_research(p,w):
    p.locator("#tellus").click()
    check_priority(p,"pyramid:T13")
    p.locator("#research-panel img").evaluate("img=>img.decode()")
    p.locator("#flat-view").click()
    open_list(p)
    p.locator("#more-series summary").click()
    for key in ["direction","coast","water","visual","archive"]:
        if key == "visual" and not context["visual"]:
            continue
        p.locator(f'#extras [value={key}]').check()
    check_catalogue(p,ranked+unrated)
    assert total_on_map(p)==len(ranked)+len(unrated)
    p.locator("#no-colours").click()
    assert total_on_map(p)==len(unrated)
    assert p.locator(".atlas-result").evaluate_all("els=>els.map(e=>e.dataset.key)")==unrated
    choose(p,"archive:LN04-R1")
    check_priority(p,"archive:LN04-R1")
    position=p.locator("#record-position")
    single=position.inner_text()
    p.locator('#research-panel [data-pose="joint"]').click()
    expect(position).not_to_have_text(single)
    assert "pose=joint" in p.url
    check_priority(p,"archive:LN04-R1")
    p.locator('#research-panel [data-pose="single"]').click()
    expect(position).to_have_text(single)
    choose(p,"archive:N20-03")
    check_priority(p,"archive:N20-03")
    expect(p.locator('#research-panel [data-pose="joint"]')).to_have_count(0)
    open_list(p)
    p.locator("#all-colours").click()
    choose(p,"pyramid:PIA00149")
    panel=p.locator("#research-panel")
    expect(panel).to_contain_text("B3")
    panel.locator(".radar-tools button").click()
    frame=panel.locator(".stereo-window")
    image=frame.locator("img")
    image.evaluate("el=>el.decode()")
    bounds=image.bounding_box()
    assert abs(bounds["width"]-2*bounds["height"])<1
    proof=read(Path("research/layers/run.json"))["scenes"]
    best=next(i for i in proof if i["id"]=="PIA00149")["counts"]["pyramid"]["best"]
    k=600/1536
    expect(frame.locator("svg")).to_be_visible()
    size=best["side_px"]*k
    check_rectangles(frame, [(960*k,192*k,384*k,384*k,0),
                             ((best["x"]+.5)*k,(best["y"]+.5)*k,size,size,best["deg"])])
    choose(p,"direction:PIA00149-A3")
    check_priority(p,"direction:PIA00149-A3")
    expect(p.locator("#research-panel rect")).to_have_attribute("x","201")
    choose(p,"coast:"+context["coast"][0]["id"])
    check_priority(p,"coast:"+context["coast"][0]["id"])
    p.locator('[data-gel="310"]').click()
    expect(p.locator("#research-panel .quiet strong")).to_contain_text("310 m")
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    p.locator("#clear-filters").click()
    assert total_on_map(p)==len(default_keys)
    expect(p.locator("#extras [value=visual]:checked")).to_have_count(0)
    p.locator("#default-view").click()


def check_crossings(p, w, lang):
    choose(p,"cross:PIA00147-B3-external")
    p.locator("#cross-panel").wait_for()
    assert p.locator("#radar-panel").is_hidden()
    expect(p.locator("#scan-progress")).to_be_visible()
    p.locator("#cross-overlay").wait_for()
    assert p.locator("#cross-overlay line").count()==4
    assert p.locator("#cross-score").inner_text()=="7"
    assert p.locator("#cross-angle").inner_text()=="78°"
    assert "kreuz=PIA00147-B3-external#kreuzungen" in p.url
    assert p.locator("#cross-right").is_hidden()
    p.locator("#cross-mark").click()
    assert p.locator("#cross-overlay").is_hidden()
    p.locator("#cross-mark").click()
    p.locator("#cross-zoom").click()
    assert p.locator("#cross-overlay").get_attribute("viewBox").endswith("1535 384")
    p.locator("#atla-example").click()
    p.locator("#cross-overlay").wait_for()
    assert "kreuz=ATLA-2#kreuzungen" in p.url
    check_priority(p,"pair:ATLA-2")
    assert p.locator("#cross-overlay line").count()==2
    assert p.locator("#cross-overlay").get_attribute("viewBox").endswith("160 160")
    assert p.locator("#cross-score").inner_text()==("2,7 km" if lang=="index" else "2.7 km")
    assert p.locator("#cross-image").get_attribute("src").endswith("PIA00201.png")
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    for key in ["PIA00106","PIA00083"]:
        choose(p,"cross:"+key)
        p.locator("#cross-right").click()
        p.locator("#cross-image").evaluate("img=>img.decode()")
        assert p.locator("#cross-image").get_attribute("src").endswith(key+"-Right.png")
        assert p.locator("#cross-score").inner_text()=="0"
        assert p.evaluate("document.documentElement.scrollWidth")<=w
    p.locator("#danu").click()
    expect(p.locator("#selection")).to_have_attribute("data-key","pair:PAIR-PIA00249")
    expect(p.locator("#cross-panel .radar-links a").first).to_have_attribute(
        "href", "https://github.com/AlexanderR1991/VENUS/tree/main/research/atla-pairs")
    assert p.locator("#cross-overlay line").count()==2
    assert p.locator("#cross-score").inner_text()==("12,762" if lang=="index" else "12.762")
    assert p.locator("#cross-angle").inner_text()==("10,027" if lang=="index" else "10.027")
    assert ("3,977" if lang=="index" else "3.977") in p.locator("#cross-result").inner_text()
    choose(p,"pair:PAIR-PIA00106")
    p.locator("#cross-right").click()
    assert p.locator("#cross-score").inner_text()=="0"
    choose(p,"radar:PIA00083")
    assert p.locator("#cross-panel").is_hidden() and "kreuz=" not in p.url
    print("Mustersuche · 20 points, two looks and Atla",w,lang)


def check_solar(p, w, lang):
    strip=p.locator("#sonne")
    slider=strip.locator("#solar-time")
    play=strip.locator("#solar-play")
    details=strip.locator("details")
    strip.scroll_into_view_if_needed()
    expect(slider).to_be_enabled()
    assert slider.is_visible() and play.is_visible() and strip.locator("canvas#solar-venus").is_visible()
    assert slider.evaluate("e=>[e.type,e.min,e.max,e.value]")==["range","0","300","0"]
    assert not details.evaluate("e=>e.open")
    assert strip.bounding_box()["height"]<=(225 if w>850 else 275)
    def state():
        return p.locator("#water-depth").input_value(),p.locator("#selection").get_attribute("data-key")

    original=state()
    start=strip.locator("#solar-date").text_content()
    assert start and slider.get_attribute("aria-valuetext")
    details.locator("summary").click()
    assert details.evaluate("e=>e.open") and p.evaluate("document.documentElement.scrollWidth")<=w

    def readings(radius, flux, wet):
        for field,value in [("radius",radius),("flux",flux)]:
            text=strip.locator("#solar-"+field).text_content()
            assert int("".join(c for c in text if c.isdecimal()))==value,(field,text)
        share=strip.locator("#solar-wet").text_content()
        assert float(share.split("%")[0].replace(",","."))==wet,share

    readings(636000,2069,58.8)
    slider.fill("150")
    readings(662800,2307,25)
    slider.press("End")
    readings(695700,2601,0)
    assert strip.locator("#solar-date").text_content()==("Heute" if lang=="index" else "Today")
    details.locator("summary").click()
    if w==1366:
        play.click()
        p.wait_for_function("() => document.querySelector('#solar-time').valueAsNumber < 300")
        play.click()
    slider.press("Home")
    expect(strip.locator("#solar-date")).to_have_text(start)
    assert state()==original and p.evaluate("document.documentElement.scrollWidth")<=w

def check_jelitto(p, w, lang):
    de = lang == 'index'
    link = p.locator('#zuhause #jelitto')
    expect(link).to_have_attribute('href', 'jelitto.html' if de else 'jelitto-en.html')
    link.click()
    expect(p.locator('h1')).to_contain_text('Hans Jelitto')
    assert p.locator('.night img').evaluate('async e=>{await e.decode();return e.naturalWidth===1440}')
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    assert p.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].every(a=>document.getElementById(a.hash.slice(1)))")
    expect(p.locator('#hits')).to_contain_text('173')
    p.locator('#next').click()
    expect(p.locator('#entries article')).to_have_count(16)
    p.select_option('#field', 'pyramiden')
    expect(p.locator('#hits')).to_contain_text('44')
    p.locator('#query').fill('Teotihuacan')
    expect(p.locator('#entries')).to_contain_text('Sedna')
    p.locator('#query').fill('#37')
    expect(p.locator('#entries article')).to_have_count(1)
    expect(p.locator('#entries')).to_contain_text('Pyramiden und Planeten')
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.select_option('#field', 'physik')
    expect(p.locator('#entries article')).to_have_count(0)
    p.locator('#query').fill('')
    expect(p.locator('#hits')).to_contain_text('129')
    p.locator('#reset').click()
    expect(p.locator('#hits')).to_contain_text('173')
    p.locator('nav a[href="#probe"]').click()
    expect(p.locator('.lang')).to_have_js_property('href', base + ('jelitto-en.html' if de else 'jelitto.html') + '#probe')
    expected = [display(row.venus) for row in results()[0].values()]
    if not de:
        expected = [n.replace(',', '.').replace(' ', '') for n in expected]
    assert p.locator('#probe td').all_text_contents() == expected
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator('nav a[href="#sonnenmodell"]').click()
    expect(p.locator('.lang')).to_have_js_property('href', base + ('jelitto-en.html' if de else 'jelitto.html') + '#sonnenmodell')
    check_sun(p,de)
    print('Jelitto · sky, catalogue, Venus ratios and Sun', w, lang)

def enter_notebook(p):
    p.locator('footer a[href="#register"]').click()
    expect(p.locator("#story")).to_be_hidden()
    expect(p.locator("#register")).to_be_in_viewport()
    expect(p.locator("#notebook")).to_be_visible()


def select_trial(p, section):
    if not p.locator("#notebook").is_visible():
        enter_notebook(p)
    link=p.locator(f'.trials-nav a[href="#{section}"]')
    link.click()
    expect(link).to_have_attribute("aria-current","true")
    expect(p.locator("#"+section)).to_be_visible()
    # Every active chapter should give the entire width to one experiment.
    assert p.locator(".trials-nav a").evaluate_all(
        """links => links.map(a=>document.getElementById(a.hash.slice(1)))
        .filter(el=>el && el.getClientRects().length).map(el=>el.id)""")==[section]
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_sun(p,de):
    sun=p.locator("sun-model")
    def local(value):
        return value.replace(".",",") if de else value
    expect(sun.locator("[data-distance]")).to_have_text(local("6.3 cm"))
    original=sun.locator("[data-span]").get_attribute("d")
    sun.locator("input").fill("45")
    expect(sun.locator("[data-distance]")).to_have_text(local("8.13 m"))
    expect(sun.locator("[data-span]")).not_to_have_attribute("d",original)
    sun.locator('[data-view="90"]').click()
    expect(sun.locator("input")).to_have_value("90")
    expect(sun.locator("[data-distance]")).to_have_text(local("11.44 m"))
    sun.locator('[data-view="0"]').click()
    expect(sun.locator("[data-span]")).to_have_attribute("d",original)
    sun.locator("summary").click()
    for i, miss, angle in [(0,"0.45","92.9"),(1,"2.18","94.2"),(2,"14.40","89.2")]:
        sun.locator(f'[data-point="{i}"]').click()
        expect(sun.locator("[data-miss]")).to_have_text(local(miss+" m"))
        expect(sun.locator("[data-site]")).to_contain_text(local(angle+"°"))
        expect(sun.locator("[data-sky]")).to_contain_text(local("12.1°"))
    assert p.locator("html").evaluate("el=>el.scrollWidth<=el.clientWidth")
    sun.locator("summary").click()


def check_evidence(p,de):
    # The sources and the wall experiment must work both in the desk and on their own.
    expect(p.locator("html")).to_have_attribute("lang","de" if de else "en")
    assert p.locator("html").evaluate("el=>el.scrollWidth<=el.clientWidth")
    expect(p.locator('a[href*="ucl.ac.uk/"][href*="abusirtranslation1"]').first).to_be_visible()
    expect(p.locator('a[href*="austriaca.at/"][href*="0023894d.pdf"]').first).to_be_visible()
    plateau="plateau.html" if de else "plateau-en.html"
    expect(p.locator(f'a[href="{plateau}#nil"]').first).to_be_visible()
    doors=p.locator('[data-doors="2"]')
    doors.click()
    expect(p.locator("#door-result")).to_contain_text("2 direkte Wege" if de else "2 direct routes")
    expect(p.locator("#paths")).to_be_visible()
    expect(p.locator("#sealed")).to_be_hidden()
    p.locator('[data-doors="0"]').click()
    expect(doors).to_have_attribute("aria-pressed","false")
    expect(p.locator("#door-result")).to_contain_text("0 direkte Wege" if de else "0 direct routes")
    expect(p.locator("#paths")).to_be_hidden()
    # A horizontal SVG segment has a zero-height bounding box even when drawn.
    assert p.locator("#sealed").evaluate("el=>getComputedStyle(el).display!='none'")
    assert p.locator("html").evaluate("el=>el.scrollWidth<=el.clientWidth")


def check_readings(p,de):
    chapter=p.locator("#human-computer")
    expect(p.locator("[data-doors]")).to_have_count(0)
    expect(chapter.locator("a.evidence-link")).to_have_attribute(
        "href","human-computer.html" if de else "human-computer-en.html")
    plates=chapter.locator("a[data-plate]")
    expect(plates).to_have_count(4)
    assert plates.evaluate_all("links=>new Set(links.map(a=>a.href)).size===4")
    box=p.locator("#lightbox")
    for link in plates.all():
        link.scroll_into_view_if_needed()
        img=link.locator("img")
        expect(img).to_be_visible()
        assert img.evaluate("async e=>{await e.decode();return e.alt.trim().length>0}")
        link.click()
        expect(box).to_be_visible()
        expect(box.locator("#original")).to_have_js_property("href",link.evaluate("a=>a.href"))
        expect(box.locator("#picture img")).to_have_js_property("src",img.evaluate("e=>e.src"))
        assert box.evaluate("d=>d.matches(':modal') && d.scrollWidth<=d.clientWidth")
        p.keyboard.press("Escape")
        expect(box).to_be_hidden()
        expect(link).to_be_focused()
    ratio=p.locator("#ratio")
    assert ratio.evaluate("r=>[r.min,r.max,r.value]")==["50","150","60"]
    expect(p.locator("#decoded")).to_have_text("60% · Ellipse")
    ratio.fill("100")
    assert float(p.locator("#receive").get_attribute("rx"))==34
    expect(p.locator("#decoded")).to_have_text("100% · Kreis" if de else "100% · Circle")
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check_desk(p,w,de):
    # Opening an embedded study must keep the original atlas page and focus.
    previous=p.url
    desk=p.locator("#research-desk")
    child=p.frame_locator("#research-desk iframe:not([aria-busy])")
    def launch(link):
        link.click()
        expect(desk).to_be_visible()
        expect(desk.locator("iframe")).to_have_count(1)
        expect(desk.locator("iframe:not([aria-busy])")).to_be_visible(timeout=20000)
        expect(desk.locator("[data-desk-page]")).to_have_js_property("href",link.evaluate("a=>a.href"))
        assert p.url==previous
        assert desk.evaluate("""d => {
            const r=d.getBoundingClientRect();
            return r.x>=0 && r.y>=0 && r.right<=innerWidth+.5 && r.bottom<=innerHeight+.5 &&
                d.scrollWidth<=d.clientWidth && d.scrollHeight<=d.clientHeight+1;
        }""")
        expect(child.locator("html")).to_have_attribute("lang","de" if de else "en")
        assert child.locator("html").evaluate("el=>el.scrollWidth<=el.clientWidth")
        expect(child.locator("header")).to_be_hidden()
        expect(child.locator("iframe")).to_have_count(0)
    def returned(link):
        expect(desk).to_be_hidden()
        expect(desk.locator("iframe")).to_have_count(0)
        expect(link).to_be_focused()
        assert p.url==previous
    plateau="plateau.html" if de else "plateau-en.html"
    # The public landing page now links directly to the independent GIZA site.
    giza="https://alexanderr1991.github.io/GIZA/"
    expect(p.locator(f'#botschaft a[href="{giza}{plateau}#form"]')).to_have_count(1)
    for section in ("gizeh","cheops"):
        expect(p.locator(f'#aufbruch a[href="{giza}{plateau}#{section}"]')).to_have_count(1)
    # The historical desk remains available from the source register.
    enter_notebook(p)
    previous=p.url
    p.locator("#find").fill("Gizeh und der Nil")
    entry=p.locator(f'#shelves a[href="{plateau}#form"]').first
    launch(entry)
    expect(child.locator("#model")).to_have_attribute("data-scene","form",timeout=20000)
    expect(child.locator("#remaining")).to_contain_text("87,5" if de else "87.5")
    desk.locator("[data-desk-close]").click()
    returned(entry)
    entry=p.locator(f'#shelves a[href="{plateau}#gizeh"]').first
    launch(entry)
    model=child.locator("#model")
    expect(model).to_have_attribute("data-scene","gizeh",timeout=20000)
    expect(child.locator("#reise")).to_be_hidden()
    expect(child.locator("#chapters a[data-scene]")).to_have_count(7)
    child.locator('a[data-scene="nil"]').click()
    expect(model).to_have_attribute("data-scene","nil")
    expect(desk.locator("[data-desk-page]")).to_have_js_property("href",base+plateau+"#nil")
    # Exercise Escape while focus is inside the frame.
    p.keyboard.press("Escape")
    returned(entry)

    p.locator('.spine [href="#human-computer"]').click()
    previous=p.url
    entry=p.locator("#human-computer a.evidence-link")
    launch(entry)
    check_evidence(child,de)
    p.keyboard.press("Escape")
    returned(entry)

    p.locator(".launch").click()
    expect(p.locator("#notebook")).to_be_hidden()
    enter_notebook(p)
    previous=p.url
    hans="jelitto.html" if de else "jelitto-en.html"
    p.locator("#find").fill("Jelitto")
    entry=p.locator(f'#shelves a[href="{hans}"]').first
    launch(entry)
    expect(child.locator(".night img")).to_be_visible()
    expect(child.locator("#sonnenmodell")).to_be_hidden()
    tabs=child.locator(".desk-chapters")
    expect(tabs.locator("a")).to_have_count(5)
    tabs.locator('a[href="#man"]').click()
    expect(child.locator("#man")).to_be_visible()
    tabs.locator('a[href="#werk"]').click()
    expect(child.locator("#hits")).to_contain_text("173")
    child.locator("#query").fill("#37")
    expect(child.locator("#entries article")).to_have_count(1)
    child.locator('.desk-chapters a[href="#probe"]').click()
    expect(child.locator("#werk")).to_be_hidden()
    expect(child.locator("#probe")).to_be_visible()
    assert child.locator("html").evaluate("el=>el.scrollWidth<=el.clientWidth")
    child.locator('#probe a[href$="#planeten"]').click()
    expect(child.locator("#model")).to_have_attribute("data-scene","planeten",timeout=20000)
    desk.locator("[data-desk-back]").click()
    expect(child.locator("#probe")).to_be_visible()
    tabs.locator('a[href="#sonnenmodell"]').click()
    expect(child.locator("#sonnenmodell")).to_be_visible()
    expect(child.locator("#probe")).to_be_hidden()
    check_sun(child,de)
    child.locator(".epoch-note summary").click()
    expect(child.locator(".epoch-note p")).to_contain_text("1.246" if de else "1,246")
    desk.locator("[data-desk-close]").click()
    returned(entry)
    if w==320:
        # Register entries are generated by book.js and include deep links.
        previous=p.url
        p.locator("#find").fill("Jelitto")
        entry=p.locator('#shelves a[href$="#probe"]')
        launch(entry)
        expect(child.locator("#probe")).to_be_visible()
        desk.locator("[data-desk-close]").click()
        returned(entry)
        entry=p.locator('#shelves a[href$="#sonnenmodell"]')
        launch(entry)
        expect(child.locator("sun-model")).to_be_visible()
        desk.locator("[data-desk-close]").click()
        returned(entry)
        p.locator("#find").clear()
    p.locator(".launch").click()
    expect(p.locator("#notebook")).to_be_hidden()
    print("Embedded model and catalogue",w,"de" if de else "en")


def check_opening(p,w,de):
    question=p.locator("#botschaft h1")
    expect(question).to_be_in_viewport()
    expect(question).to_contain_text("100.000" if de else "100,000")
    expect(p.locator("#botschaft strong")).to_contain_text("87,5" if de else "87.5")
    # Keep the entire comparison visible before the first scroll.
    sheet=p.locator("#botschaft .contact-sheet")
    expect(sheet).to_be_in_viewport(ratio=0.99)
    print("Opening",w,question.bounding_box(),sheet.bounding_box())
    for note in ("speicher","inschrift"):
        details=p.locator("#"+note)
        expect(details).to_have_js_property("open",False)
        details.locator("summary").click()
        expect(details.locator("p").first).to_be_visible()
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        details.locator("summary").click()
    expect(p.locator("#botschaft a[data-plate]")).to_have_count(3)
    box=p.locator("#lightbox")
    for plate in ("light","echo","mons"):
        link=p.locator(f'#botschaft a[data-plate="{plate}"]')
        link.locator("img").evaluate("img=>img.decode()")
        link.click()
        expect(box).to_be_visible()
        expect(box.locator("#original")).to_have_js_property("href",link.evaluate("a=>a.href"))
        expect(box.locator("#picture img")).to_be_visible()
        if plate=="mons":
            expect(link.locator(".edge-length")).to_have_text("≈ 700 m")
            scene=box.locator(".maxwell-study")
            expect(scene.locator('.mx-detail canvas[width="100"]')).to_have_count(1)
            expect(scene.locator(".mx-frames button")).to_have_count(3)
            expect(scene.locator(".mx-options button")).to_have_count(3)
            scene.locator(".mx-options button").nth(2).click()
            expect(scene.locator(".mx-detail canvas")).to_have_attribute("width","84")
            if w in (1366,390,768):
                def image(which):
                    return scene.locator(which+" canvas").evaluate("c=>c.toDataURL()")
                overview=image(".mx-scene")
                modes={}
                for mode in ("raw","smooth","edges","contrast"):
                    scene.locator(f'.mx-filters [data-mode="{mode}"]').click()
                    modes[mode]=image(".mx-detail")
                    assert image(".mx-scene")==overview
                assert len(set(modes.values()))==4
                scene.locator(".mx-level input").fill("0")
                assert image(".mx-detail")==modes["raw"]
                scene.locator(".mx-level input").fill("70")
                assert image(".mx-detail")==modes["contrast"]
            scene.locator(".mx-toggle").click()
            expect(scene.locator(".mx-frames")).to_be_hidden()
            expect(box.locator(".edge-length")).to_be_hidden()
        if plate=="light":
            box.locator("#reframe").click()
            expect(box.locator("#picture.zoom > img")).to_be_visible()
            box.locator("#reframe").click()
            expect(box.locator("#picture.zoom")).to_have_count(0)
        else:
            expect(box.locator("#picture .film")).to_be_visible()
            box.locator("#reframe").click()
            expect(box.locator("#picture > img")).to_be_visible()
        assert box.evaluate("d=>d.matches(':modal') && d.scrollWidth<=d.clientWidth")
        p.keyboard.press("Escape")
        expect(box).to_be_hidden()
        expect(link).to_be_focused()
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    p.locator('.mast a[href="#radar"]').click()


def check_rectangles(layer, expected):
    frames = layer.locator("rect").evaluate_all("""rr=>rr.map(r=>[
        r.x.baseVal.value+r.width.baseVal.value/2, r.y.baseVal.value+r.height.baseVal.value/2,
        r.width.baseVal.value, r.height.baseVal.value, r.transform.baseVal.getItem(0).angle])""")
    assert len(frames)==len(expected)
    for target, actual in zip(expected, frames):
        assert all(abs(a-b)<.001 for a,b in zip(target, actual, strict=True))


def check_highland_pairs(panel, names):
    records = read(Path("research/survey/B161-232-controls.json"))["records"]
    pairs = panel.locator(".highland-pair")
    expect(pairs).to_have_count(len(names))
    for i, name in enumerate(names):
        source = records["V161-"+name]
        expect(pairs.nth(i).locator("img")).to_have_attribute("src",source["image"])
        x, y = source["origin"]
        pose = source["pose"]
        points = [(pose["x"]-x+dx,pose["y"]-y) for dx in (0,300)]
        check_samples(pairs.nth(i), points, pose["side_px"], pose["deg"])


def check_samples(panel, points, size, angle=0):
    layer = panel.locator(".stereo-window svg")
    photo = panel.locator(".stereo-window img")
    assert photo.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [600, 300]
    switch = panel.locator(".radar-tools:not(.terrain-comparison .radar-tools) button")
    expect(layer).to_be_hidden()
    switch.click()
    expect(layer).to_be_visible()
    expect(switch).to_have_attribute("aria-pressed", "true")
    check_rectangles(layer, [(x+.5, y+.5, size, size, angle) for x,y in points])
    switch.click()
    expect(layer).to_be_hidden()


def check_corona(panel, de):
    source = "media/radar/B079-016-context.jpg"
    expect(panel.locator('a[href$="/survey/B079-016-context.json"]')).to_have_count(1)
    link = panel.locator(f'a.stereo-window[href="{source}"]')
    photo = link.locator("img")
    expect(photo).to_have_attribute("src", source)
    assert photo.evaluate("async i=>{await i.decode();return i.naturalWidth}") == 1024
    assert photo.get_attribute("alt").strip()
    overlay = link.locator("svg")
    toggle = panel.get_by_role("button", name="Corona und Messstreifen" if de else "Corona and survey strip",
                               exact=True)
    expect(toggle).to_have_attribute("aria-pressed", "false")
    expect(overlay).to_be_hidden()
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "true")
    expect(overlay).to_be_visible()
    proof = read(Path("research/survey/B079-016-context.json"))
    assert hashlib.sha256((Path("site")/source).read_bytes()).hexdigest() == proof["preview"]["sha256"]
    assert overlay.get_attribute("viewBox") == "0 0 1024 1024"
    coords = overlay.evaluate("""s => Array.from(s.querySelectorAll("circle, ellipse"), n =>
        (n.tagName === "ellipse" ? ["cx","cy","rx","ry"] : ["cx","cy"]).map(k => Number(n.getAttribute(k))))""")
    ref = proof["reference"]
    assert coords == [ref["xy"]+ref["referenceRadiiPx"], proof["marks"]["7dade4b0"]["xy"],
                      proof["marks"]["b0ee626e"]["xy"]]
    y1, y2 = proof["preview"]["stripY"]
    assert overlay.locator("path").first.get_attribute("d") == f"M0 {y1} H1024 M0 {y2} H1024"
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "false")
    expect(overlay).to_be_hidden()


def check_levels(slider, initial, model):
    # Drive the globe in the opposite direction and check every setting against the independent model.
    counts = slider.evaluate("""(s,v)=>{
        const set = n => {s.value=n;s.dispatchEvent(new Event('input',{bubbles:true}))};
        const lines = [...document.querySelectorAll('.terrain-line')];
        const rows = Array.from({length:71}, (_,i)=>{
            set(10*i);
            return Object.fromEntries(lines.map(l=>[l.dataset.job,l.querySelector('span+span').textContent]));
        });
        set(v);
        return rows;
    }""",initial)
    assert counts == [{k:f"{r['valid']-r['wet'][i]} / {r['valid']}" for k,r in model.items()} for i in range(71)]


def check_control_marks(panel, code):
    row = read(Path("research/survey/B180-048-readings.json"))["records"][code]
    a, b = (row["marks"][k] for k in ("first", "second"))
    dx, dy = (b[k]-a[k] for k in ("x", "y"))
    assert row["overlap65"]["validPx"] == (65-abs(dx))*(65-abs(dy))
    check_samples(panel, [(150,150), (150+dx,150+dy)], 65)


def check_chain_153(panel, code):
    row = next(r for r in read(Path("site/media/radar/context.json"))["visual"] if r["id"] == code)
    trace = read(Path("research/survey/B153-016-chain.json"))
    (x0, y0), (x1, y1) = trace["segmentXY"]
    view = panel.locator(".stereo-window").first
    layer = view.locator("svg")
    buttons = panel.locator(".radar-tools").first.locator("button")
    expect(panel.locator('a[href$="/survey/B153-016-chain.json"]')).to_have_count(1)
    expect(layer).to_be_hidden()
    for i, level in enumerate(trace["prominenceDN"]):
        buttons.nth(i+1).click()
        expect(buttons.nth(i+1)).to_have_attribute("aria-pressed", "true")
        expect(layer).to_be_visible()
        points = []
        sides = ["Left", "Right"] if row["look"] == "Left" else ["Right", "Left"]
        for j, side in enumerate(sides):
            for x in trace["profiles"][0][side][str(level)]["x"]:
                if -150 <= x-row["x"] < 150:
                    y = round(y0+(y1-y0)*(x-x0)/(x1-x0))
                    points.append([300*j+150.5+x-row["x"], 150.5+y-row["y"]])
        assert points == layer.locator("circle").evaluate_all(
            "rings => rings.map(r=>[r.cx.baseVal.value, r.cy.baseVal.value])")
    buttons.nth(0).click()
    expect(layer).to_be_hidden()


def check_ridge_151(page, panel):
    data = read(Path("research/survey/B151-240-water.json"))
    comparison = read(Path("research/survey/B151-320-water.json"))
    for suffix in (".md", "-water.json", "-rows.json", "-bridge.json"):
        expect(panel.locator(f'a[href$="/survey/B151-240{suffix}"]')).to_have_count(1)
    view = panel.locator(".terrain-comparison")
    profile = view.locator(".relief-transect")
    slider = profile.locator("input")
    buttons = profile.locator(".relief-jumps button")
    expect(buttons).to_have_count(3)
    for i, column, row in ((2, 1536, 1), (1, 1523, 2), (0, 1515, 1)):
        buttons.nth(i).click()
        expect(buttons.nth(i)).to_have_attribute("aria-pressed", "true")
        expect(slider).to_have_value(str(data["columns"].index(column)))
        expect(profile.locator(".relief-values div").nth(row)).to_have_class("relief-focus")
    actual = view.evaluate("""s => {
        const input = document.querySelector('#water-depth'), start = input.value;
        const slider = s.querySelector('.relief-transect input'), column = slider.value;
        const set = (e,v) => { e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); };
        const num = str => Number(str.replace(/[^0-9-]/g,''));
        const levels = Array.from({length:71}, (_,i) => {
            set(input,10*i);
            const clearance = num(s.querySelector('.relief-clearance').textContent.split('·').pop());
            return [clearance,...[...s.querySelectorAll('.terrain-line')].map(e =>
               [e.dataset.job,e.querySelector('span:last-of-type').textContent])];
        });
        const columns = Array.from({length:Number(slider.max)+1}, (_,i) => {
            set(slider,i);
            const heights = selector => [...s.querySelectorAll(selector)].map(e=>num(e.textContent));
            const rim = heights('.ridge-neighbours b');
            return [s.querySelector('.relief-location b').textContent.slice(-8),
                    [rim[0],...heights('.relief-values b'),rim[1]]];
        });
        set(slider,column);
        set(input,start);
        return {levels, columns};
    }""")
    low = min(map(min, data["heightsM"]))
    other = comparison["scale"]["strips"]["B151-320"]
    for i, (gap, local, opposite) in enumerate(actual["levels"]):
        assert gap == (round(low-data["scale"]["levelM"][i]) if i else 0)
        assert local == ["B151-240", str(data["scale"]["strips"]["B151-240"]["dry"][i])+" / 150"]
        assert opposite == ["B151-320", str(other["valid"]-other["wet"][i])+" / "+str(other["valid"])]
    assert len(actual["columns"]) == len(data["columns"])
    for i, col in enumerate(data["columns"]):
        name, = [id for id, info in data["windows"].items() if col in info["columns"]]
        assert actual["columns"][i] == [name, [line[i] for line in data["extended"]["heightsM"]]]


def check_polar_298(page, panel):
    data = read(Path("research/survey/B298-016-water.json"))
    for suffix in (".md", "-water.json", "-controls.json", "-network.json"):
        expect(panel.locator(f'a[href$="/survey/B298-016{suffix}"]')).to_have_count(1)
    view = panel.locator(".terrain-comparison")
    rim = view.locator(".polar-rim")
    expect(rim.locator(".polar-probe")).to_have_text(str(data["extremes"]["maximum"]["probeHeightM"]))
    expected = data["southRim"]["heightsM"][-2:]
    assert [int(h) for h in rim.locator(".polar-row span").all_text_contents()] == sum(expected, [])
    actual = view.evaluate("""s => {
        const input = document.querySelector('#water-depth'), start = input.value;
        const set = v => {
            input.value = v;
            input.dispatchEvent(new Event('input',{bubbles:true}));
        };
        const dry = sel => Number(s.querySelector(sel).textContent.match(/[0-9]+/)[0]);
        const values = Array.from({length:71}, (_,i) => {
            set(i*10);
            return [dry(".polar-sample"),dry('[data-job="B298-016"] span:last-of-type'),
              ...Array.from(s.querySelectorAll('.polar-row'), r=>r.querySelectorAll('[data-state=dry]').length)];
        });
        set(start);
        return values;
    }""")
    for i, (sample, strip, inside, outside) in enumerate(actual):
        assert sample == data["probeCurve"]["dry"][i]
        assert strip == data["scale"]["strips"]["B298-016"]["dry"][i]
        assert outside == data["southRim"]["dryOutside"][i]
        if i >= 31:
            assert inside == strip
    details = panel.locator(".polar-cells")
    details.locator("summary").click()
    toggle = details.locator("button")
    image = details.locator("img")
    for i, suffix in enumerate(("", "#lines", "")):
        if i:
            toggle.click()
        expect(image).to_have_attribute("src", "media/radar/B298-016-cells.svg"+suffix)
        expect(toggle).to_have_attribute("aria-pressed", "true" if suffix else "false")
        image.evaluate("img => img.decode()")
    details.locator("summary").click()


def check_highland_153(page, panel):
    data = read(Path("research/survey/B153-016-water.json"))
    for suffix in (".md", "-water.json", "-controls.json"):
        expect(panel.locator(f'a[href$="/survey/B153-016{suffix}"]')).to_have_count(1)
    view = panel.locator(".terrain-comparison")
    profile = view.locator(".relief-transect")
    slider = profile.locator("input")
    globe = page.locator("#water-depth")
    start = globe.input_value()
    # Read the expected columns from the source grid, independently of the profile buttons.
    probes = {tuple(p) for p in data["probes"]["centres"]}
    heights = {(r, c): h for r, line in zip(data["rows"], data["heightsM"])
               for c, h in zip(data["columns"], line)}
    targets = [max(probes, key=heights.get), max(heights, key=heights.get), min(heights, key=heights.get)]
    expect(slider).to_have_value(str(data["columns"].index(targets[1][1])))
    buttons = profile.locator(".relief-jumps button")
    expect(buttons).to_have_count(3)
    for i, (row, column) in enumerate(targets):
        btn = buttons.nth(i)
        btn.click()
        expect(btn).to_have_attribute("aria-pressed", "true")
        expect(slider).to_have_value(str(data["columns"].index(column)))
        focus = profile.locator(".relief-values div").nth(data["rows"].index(row))
        expect(focus).to_have_class("relief-focus")
        assert int("".join(c for c in btn.inner_text() if c.isdigit())) == heights[row, column]
    # At the minimum, exercise every model level. At maximum water, traverse all 50 columns.
    actual = view.evaluate("""s => {
        const input = document.querySelector('#water-depth'), box = s.querySelector('.relief-transect');
        const slider = box.querySelector('input'), set = (e,v) => {
            e.value=v;
            e.dispatchEvent(new Event('input',{bubbles:true}));
        };
        const num = str => Number(str.replace(/[^0-9-]/g,''));
        const gap = () => num(box.querySelector('.relief-clearance').textContent.split('·').pop());
        const levels = Array.from({length:71}, (_,i) => {
            set(input,10*i);
            return [gap(),Object.fromEntries([...s.querySelectorAll('.terrain-line')].map(r =>
                [r.dataset.job,r.querySelector('span:last-of-type').textContent]))];
        });
        const columns = Array.from({length:Number(slider.max)+1}, (_,i) => {
            set(slider,i);
            const pos = box.querySelector('.relief-location b').textContent;
            return [pos.slice(-8),Number(pos.split('° W')[0].replace(',','.')),
                num(box.querySelector('.relief-location span').textContent),
                [...box.querySelectorAll('.relief-values b')].map(el=>num(el.textContent)),gap()];
        });
        return {levels,columns};
    }""")
    scale = data["scale"]
    for i, (gap, counts) in enumerate(actual["levels"]):
        assert counts == {job: f"{v['dry'][i]} / {v['valid']}" for job, v in scale["strips"].items()}
        assert gap == (round(min(heights.values())-scale["levelM"][i]) if i else 0)
    assert len(actual["columns"]) == len(data["columns"])
    for i, column in enumerate(data["columns"]):
        window, = [name for name, info in data["windows"].items() if column in info["columns"]]
        values = [heights[row, column] for row in data["rows"]]
        assert actual["columns"][i] == [window, round(360-data["lonEastDeg"][i], 2),
                                       max(values)-min(values), values, round(min(values)-scale["levelM"][-1])]
    for button in view.locator(".radar-tools button").all():
        button.click()
        expect(globe).to_have_value(button.get_attribute("value"))
        expect(button).to_have_attribute("aria-pressed", "true")
    buttons.nth(1).click()
    globe.evaluate("""(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}""", start)


def check_north_profile(page, panel):
    data = read(Path("research/survey/B052-016-water.json"))
    expect(panel.locator('a[href$="/survey/B052-016.md"]')).to_have_count(1)
    view = panel.locator(".terrain-comparison")
    actual = view.evaluate("""s => {
        const input = document.querySelector('#water-depth'), start = input.value;
        function set(d) {
            input.value = d;
            input.dispatchEvent(new Event('input',{bubbles:true}));
        }
        try {
            return Array.from({length:71}, (_,i) => {
                set(10*i);
                return Object.fromEntries([...s.querySelectorAll('.terrain-line')].map(r =>
                    [r.dataset.job, r.querySelector('span:last-of-type').textContent]));
            });
        } finally { set(start); }
    }""")
    for i, observed in enumerate(actual):
        assert observed == {job: f"{v['dry'][i]} / {v['valid']}"
                            for job,v in data['scale']['strips'].items()}
    rim = view.locator(".northern-edge")
    reveal = rim.locator(":scope > button")
    cases = {v['heightM']:v for v in data['isolatedOnlyInStrip']}
    for button in rim.locator('.contact-picker button').all():
        point = cases[int(button.inner_text().split()[0])]
        button.click()
        expect(page.locator('#water-depth')).to_have_value(str(point['toGELm']))
        expect(rim.locator('.edge-grid .hidden-rim')).to_have_count(len(point['outsideStrip']))
        expect(rim.locator('.edge-grid .wet')).to_have_count(1)
        reveal.click()
        level = data['scale']['levelM'][point['toGELm']//10]
        wet = sum(z < level for z in point['adjacentM'].values())
        assert wet > 0
        expect(rim.locator('.edge-grid .wet.rim')).to_have_count(wet)
        expect(rim.locator('[aria-live]')).to_contain_text(f"{wet} / 8")
        reveal.click()
    assert len(cases) == 4


def check_dry_template(page, panel):
    evidence = read(Path("research/survey/B166-280-hit.json"))
    pose = evidence["pose"]
    for i, key in enumerate(("context","detail")):
        sample = panel.locator(".dry-sample").nth(i)
        frame = evidence["images"][key]
        expect(sample.locator("img")).to_have_attribute("src",frame["source"].removeprefix("site/"))
        check_samples(sample, [(149.5,149.5),(449.5,149.5)], 300*pose["side_px"]/frame["width"], pose["deg"])
    grid = panel.locator(".grid-forecast")
    grid.locator("summary").click()
    canvas = grid.locator("canvas")
    expect(canvas).to_be_visible()
    controls = grid.locator("button")
    samples = read(Path("site/media/radar/B166-280-grids.json"))["fields"]["V166-287"][0]
    for i,trial in enumerate(samples["trials"]):
        controls.nth(i).click()
        expect(controls.nth(i)).to_have_attribute("aria-pressed","true")
        count = sum(bool(p[2]) for p in trial)
        expect(grid.locator("[aria-live]")).to_contain_text(f"{count} / 9")
    image = canvas.evaluate("e => e.toDataURL()")
    controls.last.click()
    assert image != canvas.evaluate("e => e.toDataURL()")
    grid.locator("summary").click()


def check_dry_profile(page, panel):
    evidence = read(Path("research/survey/B166-280-water.json"))
    section = panel.locator(".terrain-comparison")
    expect(panel.locator('a[href$="/survey/B166-280-water.json"]')).to_have_count(1)
    results = section.evaluate("""s => {
        const input = document.querySelector('#water-depth'), start = input.value;
        function set(d) {
            input.value = d;
            input.dispatchEvent(new Event('input',{bubbles:true}));
        }
        try {
            return Array.from({length:71}, (_,i) => {
                set(10*i);
                return [s.querySelector('[data-job="B166-280"] span:last-of-type').textContent,
                        s.querySelector('.terrain-margin').textContent];
            });
        } finally { set(start); }
    }""")
    scale = evidence["scale"]
    for i, (count, text) in enumerate(results):
        assert count == f"{150-scale['strips']['B166-280']['wet'][i]} / 150"
        if i:
            assert f"{round(2900-scale['levelM'][i])} m" in text
    assert "1515 m" in results[-1][1]


def check_control_template(page, panel):
    check_model_coast(page, panel, "B180-048")
    record = read(Path("research/survey/B180-048-controls.json"))["records"]["V180-052-Left-strongest"]
    sample = panel.locator(".control-template")
    expect(sample.locator(".stereo-window img")).to_have_attribute("src", record["image"])
    expect(sample.locator('a[href$="/survey/B180-048-controls.json"]')).to_have_count(1)
    best = record["pose"]
    u, v = record["origin"]
    check_samples(sample, [(best["x"]-u, best["y"]-v)], best["side_px"], best["deg"])


def check_model_coast(page, panel, batch="B194-104"):
    control = batch == "B180-048"
    evidence = read(Path(f"research/survey/{batch}-water.json"))
    if control:
        examples = [evidence["switches"][i] for i in evidence["exampleIndices"]]
        examples.extend(s for s in evidence["switches"] if s["heightM"] == 831)
        assert [x["heightM"] for x in examples] == [364, 364, 831, 831]
        depths = [90,100,110,120,300,310,320]
    else:
        examples = [evidence["switches"][evidence["exampleIndex"]]]
        examples.extend(s for s in evidence["switches"] if s["heightM"] == 817)
        assert len(examples) == 3
        depths = [100,110,300,310,320]
    valid = evidence["summary"]["cells"] - evidence["summary"]["missing"]
    section = panel.locator(".terrain-comparison")
    globe = page.locator("#water-depth")
    initial = globe.input_value()
    contact = section.locator(".coast-contacts")
    expect(contact.locator(".contact-picker button")).to_have_count(len(examples))
    # Each step changes the same globe state. Read the updated grids without extra animations.
    steps = section.evaluate("""(s,depths) => depths.map(depth=>{
        s.querySelector('button[value="'+depth+'"]').click();
        const panels=Array.from(s.querySelectorAll('.contact-picker button'), b=>{
            b.click();
            const cells=Array.from(s.querySelectorAll('.edge-grid div'));
            return {heights:cells.map(c=>Number(c.querySelector('b').textContent.replace(/[^0-9-]/g,''))),
                    wet:cells.map(c=>c.classList.contains('wet')),
                    counts:s.querySelector('.coast-contacts [aria-live]').textContent.match(/[0-9]+/g).map(Number)};
        });
        return {depth:Number(document.querySelector('#water-depth').value),panels,
                dry:s.querySelector('.terrain-line span:last-of-type').textContent};
    })""", depths)
    for d, step in zip(depths, steps, strict=True):
        assert d == step["depth"]
        wet = evidence["scale"]["strips"][batch]["wet"][d//10]
        assert step["dry"] == f"{valid-wet} / {valid}"
        for cell, displayed in zip(examples, step["panels"], strict=True):
            heights = [cell["adjacentM"][k] if k else cell["heightM"]
                       for k in ("NW", "N", "NE", "W", "", "E", "SW", "S", "SE")]
            states = [h < evidence["levelsM"][str(d)] for h in heights]
            assert displayed["heights"] == heights and displayed["wet"] == states
            assert displayed["counts"] == [sum(states[1::2]), 4, sum(states[::2])-states[4], 4]
    globe.evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", initial)


def check_equator(page, panel):
    evidence = read(Path("research/survey/B151-320-water.json"))
    example = evidence["switches"][evidence["exampleIndex"]]
    heights = example["adjacentM"]
    values = [heights[d] if d else example["heightM"]
              for d in ("NW", "N", "NE", "W", "", "E", "SW", "S", "SE")]
    section = panel.locator(".terrain-comparison")
    globe = page.locator("#water-depth")
    initial = globe.input_value()
    edge = section.locator(".terrain-edge")
    cells = edge.locator(".edge-grid div")
    expect(cells).to_have_count(9)
    assert cells.locator("b").evaluate_all(
        "a=>a.map(e=>Number(e.textContent.replace(/[^0-9-]/g,'')))") == values
    expect(cells.nth(7)).to_be_hidden()
    for depth in ("300", "310", "320"):
        section.locator(f'button[value="{depth}"]').click()
        expect(globe).to_have_value(depth)
        wet = evidence["scale"]["strips"]["B151-320"]["wet"][int(depth)//10]
        expect(section.locator(".terrain-line").first.locator("span").last).to_have_text(f"{147-wet} / 147")
        assert cells.evaluate_all("a=>a.map(e=>e.classList.contains('wet'))") == [
            v < evidence["levelsM"][depth] for v in values]
    expect(edge.locator(".wet:visible")).to_have_count(1)
    edge.locator("button").click()
    expect(edge.locator(".wet:visible")).to_have_count(2)
    expect(cells.nth(7)).to_be_visible()
    edge.locator("button").click()
    expect(cells.nth(7)).to_be_hidden()
    globe.evaluate("e=>{e.value='"+initial+"';e.dispatchEvent(new Event('input',{bubbles:true}))}")


def check_transect(page, panel, window_id):
    water = read(Path("research/survey/B187-296-water.json"))
    ridge = read(Path("research/survey/B187-296-profile.json"))
    section = panel.locator(".terrain-comparison")
    expect(section.locator(".terrain-line")).to_have_count(5)
    slider = section.locator(".relief-transect input")
    start = ridge["maxByWindow"][window_id]-water["columns"][0]
    expect(slider).to_have_value(str(start))
    expect(section.locator(".relief-location b")).to_contain_text(window_id)
    if window_id != "V187-296":
        return
    globe = page.locator("#water-depth")
    initial = globe.input_value()
    check_levels(globe, initial, water["scale"]["strips"])
    section.locator("button[value='310']").click()
    expect(globe).to_have_value("310")
    columns = slider.evaluate("""s=>{
        const box=s.closest('.relief-transect'), num=el=>Number(el.textContent.replace(/[^0-9-]/g,''));
        return Array.from({length:Number(s.max)+1},(_,i)=>{
            s.value=i;s.dispatchEvent(new Event("input",{bubbles:true}));
            const cells=[...box.querySelectorAll(".relief-values div")];
            return [box.querySelector(".relief-location b").textContent.slice(-8),
                    num(box.querySelector(".relief-location span")),
                    cells.map(c=>num(c.querySelector("b"))),
                    cells.map(c=>c.lastElementChild.textContent!=="Land")];
        })
    }""")
    assert columns == [[r["window"],r["spreadM"],r["heightsM"],r["below310"]] for r in ridge["columns"]]
    section.locator(".relief-transect button").click()
    expect(slider).to_have_value(str(ridge["maxSpreadColumn"]-water["columns"][0]))
    globe.evaluate("""(s,v)=>{s.value=v;s.dispatchEvent(new Event('input',{bubbles:true}))}""",initial)


def check_strip(p, panel, row):
    proof = read(Path("research/survey/B233-136-water.json"))
    mark = proof["marks"][row["id"]]
    frame = panel.locator("a[href$='B233-136-water.svg']")
    expect(frame.locator("svg rect").first).to_have_attribute("x", str(84+115*(int(row["window"][-3:])-136)))
    assert frame.locator("svg circle").evaluate_all(
        "cs=>cs.map(c=>[c.cx.baseVal.value,c.cy.baseVal.value].map(n=>Number(n.toFixed(2))))"
    ) == [mark["profileXY"],mark["stripXY"]]
    view = panel.locator(".terrain-comparison")
    expect(view.locator(".terrain-line")).to_have_count(4)
    if row["id"] != "0ac11bdb":
        return
    slider = p.locator("#water-depth")
    initial = slider.input_value()
    for depth in ("300", "310"):
        btn = view.locator('button[value="'+depth+'"]')
        btn.click()
        expect(slider).to_have_value(depth)
        expect(btn).to_have_attribute("aria-pressed", "true")
        expect(view.locator('[data-job="B233-136"] span').last).to_have_text(
            "109 / 207" if depth=="300" else "70 / 207")
    check_levels(slider, initial, read(Path("research/survey/B233-136-scale.json"))["strips"])
    expect(view.locator("button[aria-pressed=true]")).to_have_count(
        int(initial in ("0","100","300","310","320","500","700")))


def check_visual(p, w, de):
    switch = p.locator("#survey-visible")
    overlay = p.locator("#survey-overlay")
    expect(switch).to_be_checked()
    expect(overlay).to_be_visible()
    switch.uncheck()
    expect(overlay).to_be_hidden()
    switch.check()
    expect(overlay).to_be_visible()
    rows = ranked_rows("visual")
    link = p.locator("#focus-findings + #focus-visual")
    if not rows:
        expect(link).to_have_count(0)
        return
    first = rows[0]
    key = "visual:" + first["id"]
    expect(link).to_have_text(("Prüfhinweise" if de else "Review notes") + f" ({len(rows)})")
    assert link.evaluate("""a => {
        const q = new URL(a.href).searchParams;
        return [q.get('punkt'), q.get('layers'), q.get('view'), a.hash];
    }""") == [key, "visual", "1", "#radar"]
    link.click()
    expect(p.locator("#shown")).to_have_text(str(len(rows)))
    check_priority(p,key)
    check_catalogue(p,["visual:"+r["id"] for r in rows])
    panel = p.locator("#research-panel")
    # The first result can include extra close-ups, overlays and report links.
    comparison = panel.locator('a[href^="media/radar/visual/"]')
    expect(comparison).to_have_attribute("href", first["image"])
    image = comparison.locator("img")
    expect(image).to_have_attribute("src", first["image"])
    assert image.evaluate("async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]}") == [600, 300]
    expect(panel.locator(f'.radar-links a[href$="/research/{first["source"]}"]')).to_have_count(1)
    assert panel.locator("[lang=de]").all_text_contents() == [first[k] for k in ("note", "assessment", "next")]
    values = panel.locator(".stats strong").all_text_contents()
    assert [v == "—" for v in values] == [first[k] is None for k in ("opposite", "heightM")]
    assert p.evaluate("document.documentElement.scrollWidth") <= w

    rims = read(Path("research/survey/B079-008-rims.json"))["records"]
    checks = read(Path("research/survey/B079-016-offsets.json"))["records"]
    assert "7dade4b0" in checks
    assert set(checks) == {r["id"] for r in rows if r["source"].endswith("/B079-016-eb38a0bf35b6cd13.json")}
    measurements = read(Path("research/survey/B078-224-offsets.json"))["reviews"]["registered"]["records"]
    # The compact reader hides the catalogue. Use the same navigation as the findings tour.
    examples = {"1af7378d": "228", "97724c2c": "230"}
    assert set(examples) <= {r["id"] for r in rows}
    details = read(Path("site/media/radar/second-look.json"))
    for i, row in enumerate(rows):
        if i:
            p.locator("#next").click()
        code = row["id"]
        batch = Path(row["source"]).name[:8]
        if batch == "B187-296":
            expect(panel.locator(".terrain-comparison .terrain-line")).to_have_count(5)
            for suffix in ("-relief.md","-water.json","-profile.json","-readings.json","-distance.json"):
                expect(panel.locator(f'a[href$="/survey/{batch}{suffix}"]')).to_have_count(1)
            patches = [r for r in details["items"] if (r["id"],r["look"],r["kind"]) ==
                       (row["window"],row["look"],"unusual")]
            expect(panel.locator("a.patch-link")).to_have_count(len(patches))
            for item in patches:
                patch = ".".join(str(item[k]) for k in ("id","look","x","y","kind"))
                page = "aufnahmen.html" if de else "images.html"
                expect(panel.locator("a.patch-link")).to_have_attribute("href",page+f"?run={batch}&patch={patch}#second-look")
            for suffix in (".md","-cross.json","-offsets.json"):
                expect(panel.locator(f'a[href$="/survey/{batch}{suffix}"]')).to_have_count(1)
            if code == "bf952718":
                gap = read(Path("research/survey/B187-296-marks.json"))
                expect(panel.locator("img[src$='B187-296-gap.svg']")).to_have_count(1)
                expect(panel.locator("a[href$='/survey/B187-296-marks.json']")).to_have_count(1)
                expect(panel).to_contain_text("Datenlücke" if de else "data gap")
                assert gap["window"] == row["window"] and gap["look"] == row["look"]
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if batch in ("B205-232", "B209-104", "B161-232", "B137-040", "B166-280"):
            for suffix in (".md","-marks.json"):
                expect(panel.locator(f'a[href$="/survey/{batch}{suffix}"]')).to_have_count(1)
            patches = [r for r in details["items"] if (r["id"],r["look"],r["kind"]) ==
                       (row["window"],row["look"],"unusual")]
            expect(panel.locator("a.patch-link")).to_have_count(len(patches))
            for item in patches:
                patch = ".".join(str(item[k]) for k in ("id","look","x","y","kind"))
                page = "aufnahmen.html" if de else "images.html"
                expect(panel.locator("a.patch-link")).to_have_attribute("href",page+f"?run={batch}&patch={patch}#second-look")
            if batch == "B161-232":
                for suffix in ("readings", "refine", "cross", "stereo-fields"):
                    expect(panel.locator(f"a[href$='/survey/B161-232-{suffix}.json']")).to_have_count(1)
            if batch == "B209-104":
                expect(panel.locator("a[href$='/survey/B209-104-coverage.json']")).to_have_count(1)
            if code == "45b4e4e4":
                overlap = read(Path("research/survey/B161-232-readings.json"))["records"][code]
                first_mark, second_mark = (overlap["marks"][k] for k in ("first", "second"))
                assert overlap["overlap65"]["validPx"] == 3717
                dx, dy = (second_mark[k]-first_mark[k] for k in ("x","y"))
                check_samples(panel, [(x+i,150+j) for x in (150,450) for i,j in ((0,0),(dx,dy))],65)
                assert p.evaluate("document.documentElement.scrollWidth") <= w
            if code == "8015a23c":
                for suffix in ("controls","cross"):
                    expect(panel.locator(f"a[href$='/survey/B209-104-{suffix}.json']")).to_have_count(1)
                button = panel.locator(".radar-tools button")
                layer = panel.locator(".stereo-window svg")
                expect(layer).to_be_hidden()
                button.click()
                expect(layer).to_be_visible()
                expect(button).to_have_attribute("aria-pressed","true")
                xy = layer.locator("rect").evaluate_all("els=>els.map(e=>['x','y','width','height'].map(k=>+e.getAttribute(k)))")
                assert sorted(xy) == [[x,y,48,48] for x in (81,129) for y in (80,128,176)]
                button.click()
                expect(layer).to_be_hidden()
            if code in ("32713f84", "44c17132"):
                grid = code == "32713f84"
                image = "grid" if grid else "fields"
                proof = "coverage" if grid else "cross"
                expect(panel.locator(f'a[href$="/survey/{batch}-{proof}.json"]')).to_have_count(1)
                frame = panel.locator(f"a[href$='{batch}-{image}.svg']")
                image_size = frame.locator("img").evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}")
                assert image_size == ([600,300] if grid else [768,384])
                switch = panel.locator(".radar-tools button")
                layer = frame.locator("svg")
                expect(layer).to_be_hidden()
                switch.click()
                expect(layer).to_be_visible()
                expect(switch).to_have_attribute("aria-pressed","true")
                xy = layer.locator("rect").evaluate_all("els=>els.map(e=>['x','y','width','height'].map(k=>+e.getAttribute(k)))")
                assert xy == ([[118,118,65,65],[418,118,65,65]] if grid else [[150,150,150,150],[300,0,150,150]])
                switch.click()
                expect(layer).to_be_hidden()
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if batch == "B233-136":
            check_strip(p, panel, row)
            if row["look"] == "Right":
                expect(panel.locator("a.patch-link")).to_have_count(0)
                assert not any((r["id"],r["look"],r["kind"])==(row["window"],"Right","unusual")
                               for r in details["items"])
        if batch in ("B079-024", "B219-160", "B151-320", "B194-104", "B180-048", "B195-104") or (batch=="B233-136" and row["look"]=="Left"):
            item, = (r for r in details["items"] if (r["id"], r["look"], r["kind"]) ==
                     (row["window"], row["look"], "unusual"))
            patch = ".".join(str(item[k]) for k in ("id", "look", "x", "y", "kind"))
            page = "aufnahmen.html" if de else "images.html"
            expect(panel.locator("a.patch-link")).to_have_attribute("href", page+f"?run={batch}&patch={patch}#second-look")
            expect(panel.locator(f'a[href$="/survey/{batch}.md"]')).to_have_count(1)
            suffix = "scale" if batch == "B180-048" else "offsets"
            expect(panel.locator(f'a[href$="/survey/{batch}-{suffix}.json"]')).to_have_count(1)
            if code == "27d6549e":
                item = panel.locator(".matrix-detail")
                item.locator("summary").click()
                marks, smooth = item.locator("button").all()
                expect(item.locator("circle")).to_have_count(9)
                expect(item.locator("svg")).to_be_hidden()
                marks.click()
                expect(item.locator("svg")).to_be_visible()
                picks = read(Path("research/review/targeted.json"))["visual:27d6549e"]
                cx, cy = picks["crop"][:2]
                xy = item.locator("circle").evaluate_all("els=>els.map(e=>['cx','cy'].map(k=>+e.getAttribute(k)))")
                assert xy == [[x-cx+.5, y-cy+.5] for x,y in picks["points"]]
                for suffix in ("", "-raw"):
                    if suffix:
                        smooth.click()
                    image = item.locator("img")
                    expect(image).to_have_attribute("src", f"media/radar/matrix-27d6549e{suffix}.png")
                    assert image.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [64,64]
                marks.click()
                expect(item.locator("svg")).to_be_hidden()
                item.locator("summary").click()
            if batch == "B180-048" and code in ("515da7f6", "d987dcb9"):
                check_control_marks(panel, code)
            if batch in ("B194-104", "B180-048"):
                expect(panel.locator(".terrain-line")).to_have_count(5)
                for suffix in ("-water.json", "-readings.json", "-cross.json", "-stereo-fields.json"):
                    expect(panel.locator(f'a[href$="/survey/{batch}{suffix}"]')).to_have_count(1)
            if batch == "B151-320":
                expect(panel.locator(".terrain-line")).to_have_count(5)
                for suffix in ("-water.json", "-readings.json", "-distance.json"):
                    expect(panel.locator(f'a[href$="/survey/{batch}{suffix}"]')).to_have_count(1)
                if code in ("9251acd4", "40036c4a"):
                    source = read(Path("research/survey/B151-320-offsets.json"))["records"][code]
                    expect(panel.locator(".stereo-window img")).to_have_attribute("src", source["image"])
                    u, v = source["origin"]
                    check_samples(panel, [(source["x"]-u+dx, source["y"]-v) for dx in (0, 300)], 65)
            if code == "7d9c12c4":
                trace = read(Path("research/survey/B079-024-track.json"))
                model = trace["model"]
                img = panel.locator(".stereo-window img")
                expect(img).to_have_attribute("src", trace["image"])
                assert img.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [1024,384]
                layer = panel.locator(".stereo-window svg")
                switch = panel.locator(".radar-tools button")
                expect(layer).to_be_hidden()
                switch.click()
                expect(layer).to_be_visible()
                expect(switch).to_have_attribute("aria-pressed", "true")
                expect(layer).to_have_attribute("viewBox", "0 0 1024 384")
                x = model["column"] - trace["origin"][0] + .5
                y = model["row"] + model["offset"] - trace["origin"][1] + .5
                blocks = model["blocks"]
                win, = (b["dx"] for b in blocks if b["exceedsAll"])
                a,b = model["fitColumns"]
                assert win[0] == b
                stops = [blocks[0]["dx"][0], a, b, win[1], blocks[-1]["dx"][1]]
                points = [[x+d, y+d*model["risePer96"]/96] for d in stops]
                lines = layer.locator("line")
                assert lines.evaluate_all("""els => els.map(el =>
                    ["x1","y1","x2","y2"].map(k => Number(el.getAttribute(k))))""") == [
                        u+v for u,v in zip(points,points[1:])]
                assert lines.evaluate_all("els=>els.map(el=>el.hasAttribute('stroke-dasharray'))") == [True,False,False,True]
                switch.click()
                expect(layer).to_be_hidden()
                assert p.evaluate("document.documentElement.scrollWidth") <= w
        if batch == "B219-160":
            expect(panel.locator('a[href$="/survey/B219-160-water.json"]')).to_have_count(1)
            water = panel.locator("a[href$='B219-160-water.svg']")
            expect(water.locator("svg rect")).to_have_count(2)
            x = 84 + 115*(int(row["window"][-3:])-160)
            expect(water.locator("svg rect").first).to_have_attribute("x", str(x))
            if code == "ef7bbdea":
                expect(panel.locator('a[href$="/survey/B219-160-arcs.json"]')).to_have_count(1)
                proof = read(Path("research/survey/B219-160-arcs.json"))
                marks = panel.locator("a[href$='B219-160-arcs.svg'] svg circle")
                assert marks.evaluate_all("els=>els.map(e=>[+e.getAttribute('cx'),+e.getAttribute('cy')])")==[
                    m["svgXY"] for m in proof["anchors"].values()]
            for k, layer in enumerate(panel.locator(".stereo-window").all()):
                btn = panel.locator(".radar-tools button").nth(k)
                assert layer.locator("img").evaluate("async i=>{await i.decode();return i.naturalWidth===+i.getAttribute('width')}")
                expect(layer.locator("svg")).to_be_hidden()
                btn.click()
                expect(layer.locator("svg")).to_be_visible()
                btn.click()
                expect(layer.locator("svg")).to_be_hidden()
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if code in checks:
            assert checks[code]["window"] == row["window"] and checks[code]["look"] == row["look"]
            expect(panel.locator('a[href$="/survey/B079-016-third.md"]')).to_have_count(1)
            page = "aufnahmen.html" if de else "images.html"
            target = panel.locator("a.patch-link").get_attribute("href")
            assert target.startswith(page + "?run=B079-016&patch=" + row["window"] + "." + row["look"] + ".")
            assert target.endswith(".unusual#second-look")
            expect(panel.locator('a[href$="/survey/B079-016.md"]')).to_have_count(1)
            expect(panel.locator('a[href$="/survey/B079-016-offsets.json"]')).to_have_count(1)
            if code == "7dade4b0":
                check_priority(p, "visual:"+code)
                check_corona(panel, de)
                third = panel.locator("details:has(img[src$='B079-016-corona.svg'])")
                third.locator("summary").click()
                facts = read(Path("research/survey/B079-016-strip.json"))
                assert target.endswith("V079-022.Left.1152.0.unusual#second-look")
                photo = third.locator(".stereo-window img")
                expect(photo).to_have_attribute("src", facts["image"])
                assert photo.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [1536,384]
                layer = third.locator(".stereo-window svg")
                expect(layer).to_have_attribute("viewBox", "0 0 1536 384")
                button = third.locator(".radar-tools button")
                expect(layer).to_be_hidden()
                button.click()
                expect(layer).to_be_visible()
                expect(button).to_have_attribute("aria-pressed", "true")
                for i, label in enumerate(["reference","sight"]):
                    mark = layer.locator("circle").nth(i)
                    for attr, pos in zip(["cx","cy"], facts[label]["xy"]):
                        assert abs(float(mark.get_attribute(attr))-pos/2) < .001
                radius = float(layer.locator("circle").first.get_attribute("r"))
                assert radius*2*facts["stepKm"] == facts["reference"]["radiusKm"]
                button.click()
                expect(layer).to_be_hidden()
                third.locator("summary").click()
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if row["source"].endswith("/B079-008-eb38a0bf35b6cd13.json"):
            expect(panel.locator('a[href$="/survey/B079-008.md"]')).to_have_count(1)
            expect(panel.locator('a[href$="/survey/B079-008-offsets.json"]')).to_have_count(1)
            if code == "9d1230cb":
                marks = read(Path("research/survey/B079-008-landmarks.json"))["unitkak"]
                transect = read(Path("research/survey/B079-008-context.json"))
                layers = panel.locator(".stereo-window svg")
                expect(layers).to_have_count(2)
                for k in range(2):
                    btn = panel.locator(".radar-tools button").nth(k)
                    expect(layers.nth(k)).to_be_hidden()
                    btn.click()
                    expect(layers.nth(k)).to_be_visible()
                    btn.click()
                    expect(layers.nth(k)).to_be_hidden()
                ellipse = layers.first.locator("ellipse")
                for attr in ("cx", "cy", "rx", "ry"):
                    assert abs(float(ellipse.get_attribute(attr))-marks["lpi"][attr]) < .001
                assert [float(layers.first.locator("circle").get_attribute(k)) for k in ("cx","cy")] == marks["sight"]
                cross = layers.first.locator("path").get_attribute("d").split()
                assert abs(float(cross[1])+6-marks["usgs"]["cx"]) < .001
                assert abs(float(cross[2])-marks["usgs"]["cy"]) < .001
                img = panel.locator(".stereo-window img").last
                expect(img).to_have_attribute("src", transect["image"])
                assert img.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [1536,384]
                for k,name in enumerate(("throughMarks","wsw")):
                    line = layers.last.locator("line").nth(k)
                    expected = transect["origin"]+transect[name]["lastPoint"]
                    for attr,value in zip(("x1","y1","x2","y2"), expected):
                        assert abs(float(line.get_attribute(attr))-(value+.5)/2) < .001
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if code in rims:
            sample = panel.locator(".rim-sample")
            proof = rims[code]
            expect(panel.locator('a[href$="/survey/B079-008-rims.json"]')).to_have_count(1)
            if "image" in proof:
                expect(sample.locator("img")).to_have_attribute("src", proof["image"])
                assert sample.locator("img").evaluate("async i=>{await i.decode();return i.naturalWidth}") == 486
            btns = sample.locator("button")
            for n,method in enumerate(("mean", "median"), 3):
                btns.nth(n).click()
                expect(btns.nth(n)).to_have_attribute("aria-pressed", "true")
                for j,rot in enumerate(proof[method]["centre"]["rotations"], 1):
                    btns.nth(j).click()
                    assert sample.locator("svg path").evaluate_all("aa=>aa.map(e=>e.classList.contains('bright'))") == [
                        seg["above"] for seg in rot["sectors"]]
                best = max(c["minimum"] for c in proof[method]["controls"])
                expect(panel.locator(".rim-sample + p")).to_contain_text(str(best)+"/12")
            if code == "2ba380e8":
                readings = read(Path("research/survey/B079-008-scale.json"))["readings"]
                for group, dx in (("second", -1), ("atlas", 0)):
                    btns.nth(8 if dx else 7).click()
                    rec = readings[group][code]
                    assert rec["centre"] == [409+dx, 366]
                    for k in (1, 0):
                        btns.nth(5+k).click()
                        test = rec["tests"][k]
                        for n, method in enumerate(("mean", "median"), 3):
                            btns.nth(n).click()
                            for j, bits in enumerate(test[method]["bits"], 1):
                                btns.nth(j).click()
                                expect(sample.locator("svg g")).to_have_attribute(
                                    "transform", f'translate({dx} 0) scale({test["factor"]})')
                                assert sample.locator("svg path").evaluate_all(
                                    "aa=>aa.map(e=>e.classList.contains('bright'))") == [b == '1' for b in bits]
                            best = max(test[method]["controls"])
                            expect(panel.locator(".rim-sample + p")).to_contain_text(str(best)+"/12")
                expect(panel.locator('a[href$="/survey/B079-008-second.md"]')).to_have_count(1)
            btns.nth(3).click()
            btns.first.click()
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if row["source"].endswith("/B079-000-eb38a0bf35b6cd13.json"):
            fixed = read(Path("research/survey/B079-000-offsets.json"))["records"][code]
            expect(panel.locator('a[href$="/survey/B079-000.md"]')).to_have_count(1)
            sample = panel.locator(".rim-sample")
            expect(sample).to_have_count(int("ring" in fixed))
            if "ring" in fixed:
                extra = read(Path("research/survey/B079-000-context.json"))["records"][code]
                photo = sample.locator("img")
                expect(photo).to_have_attribute("src", extra["image"])
                assert photo.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [486,486]
                left = fixed["ring"]["left"]
                paths = sample.locator("svg path")
                buttons = sample.locator("button")
                expect(paths).to_have_count(0)
                for i, rot in enumerate(left["centre"]["rotations"], 1):
                    btn = buttons.nth(i)
                    expect(btn).to_have_text(str(int(rot["turn"]*30))+"°")
                    btn.click()
                    expect(btn).to_have_attribute("aria-pressed", "true")
                    assert paths.evaluate_all("a=>a.map(e=>e.classList.contains('bright'))") == [
                        seg["above"] for seg in rot["sectors"]]
                    expect(sample.locator("figcaption")).to_contain_text(str(rot["count"])+(" von 12" if de else " of 12"))
                buttons.first.click()
                expect(paths).to_have_count(0)
                expect(panel).to_contain_text(str(max(v["minimum"] for v in left["controls"]))+"/12")
                counts = [sum(v["outcome"]=="pass" for v in extra["shifts"] if v["step"]==k) for k in (1,2,3)]
                expect(panel).to_contain_text(" · ".join(str(n)+"/8" for n in counts))
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if row["source"].endswith("/B078-240-eb38a0bf35b6cd13.json"):
            mark = read(Path("research/survey/B078-240-arcs.json"))["marks"].get(code)
            proof = read(Path("research/survey/B078-240-offsets.json"))["records"][code]
            expect(panel.locator('a[href$="/survey/B078-240-offsets.json"]')).to_have_count(1)
            expect(panel.locator("img")).to_have_count(1+int("image" in proof))
            if mark:
                check_samples(panel, mark["points"], 7)
                for variant in ("three", "five"):
                    value = str(proof["arc"][variant]["left"]["minimum"])
                    expect(panel).to_contain_text(value.replace(".", ",") if de else value)
            if "image" in proof:
                expect(panel.locator(".stereo-window img")).to_have_attribute("src", proof["image"])
                assert proof["stereo65"]["missing"] == 1
                check_samples(panel, [[150,150], [450,150]], 65)
            assert p.evaluate("document.documentElement.scrollWidth") <= w
        if row["source"].endswith("/B078-232-eb38a0bf35b6cd13.json"):
            check_priority(p, "visual:"+code)
            extra = panel.locator("details.second-reading")
            expect(extra).not_to_have_attribute("open", "")
            extra.locator("summary").click()
            number = row["window"][-3:]
            picture = "media/radar/B078-232-detail-"+number+".svg"
            expect(extra.locator("img")).to_have_attribute("src", picture)
            assert extra.locator("img").evaluate(
                "async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]}") == [600, 300]
            expect(extra.locator('a[href$="/survey/B078-232-second.json"]')).to_have_count(1)
            assert p.evaluate("document.documentElement.scrollWidth") <= w
            extra.locator("summary").click()
        if code not in examples:
            continue
        number = examples[code]
        check_priority(p, "visual:"+code)
        source = row["image"]
        path = f"media/radar/B078-224-{number}.svg"
        expect(panel.locator("img")).to_have_count(2)
        expect(panel.locator("img").first).to_have_attribute("src", source)
        expect(panel.locator("img").last).to_have_attribute("src", path)
        expect(panel.locator("a:has(img)").last).to_have_attribute("href", path)
        assert panel.locator("img").last.evaluate(
            "async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]}") == [600, 300]
        expect(panel.locator('a[href$="/survey/B078-224-registration.md"]')).to_have_count(1)
        toggle = panel.get_by_role("button", name="Versatz anzeigen" if de else "Show offset")
        prediction = measurements[code]["prediction"]
        if prediction is None:
            expect(toggle).to_have_count(0)
        else:
            layer = panel.locator(".stereo-window svg")
            expect(layer).to_be_hidden()
            toggle.click()
            expect(toggle).to_have_attribute("aria-pressed", "true")
            expect(layer).to_be_visible()
            xy = layer.locator("circle").evaluate_all(
                "els => els.map(e=>[e.cx.baseVal.value-.5,e.cy.baseVal.value-.5])")
            x, y = measurements[code]["x"], measurements[code]["y"]
            u, v = x-min(1236,max(0,x-150)), y-min(468,max(0,y-150))
            assert xy == [[u,v],[300+u,v],[300+u+prediction["dx"],v+prediction["dy"]]]
            assert layer.evaluate("""s => {
                const a=s.getBoundingClientRect(), b=s.previousElementSibling.getBoundingClientRect();
                return ['x','y','width','height'].every(k=>Math.abs(a[k]-b[k])<1)
            }""")
            toggle.click()
            expect(layer).to_be_hidden()
        assert p.evaluate("document.documentElement.scrollWidth") <= w


def check_expedition(p,w,de):
    select_trial(p,"massstab")
    earth=p.locator("giza-scale")
    earth.locator('[data-step="300"]').click()
    expect(earth.locator("output")).to_contain_text("99,2" if de else "99.2")
    earth.locator("[data-centres]").uncheck()
    expect(earth.locator("[data-centres]")).not_to_be_checked()
    select_trial(p,"licht")
    for trial, count in (("B",53),("two_tone",2),("A",82)):
        p.locator(f'[data-face="{trial}"]').click()
        expect(p.locator("#face-counts div").last).to_contain_text(f"{count} / 84")
    p.locator('[data-face="B"]').click()
    for group, value in (("strips","21 / 50"),("reverse","13 / 23"),("pilot","53 / 84")):
        p.locator("#face-source").select_option(group)
        expect(p.locator("#face-counts div").last).to_contain_text(value)
    p.locator(".launch").click()
    expect(p.locator("#notebook")).to_be_hidden()
    check_solar(p,w,"index" if de else "en")
    expect(p.locator("#sea-level")).to_have_value("390")
    for sea, left in ((340,3),(350,1),(360,0)):
        p.locator(f'[data-sea="{sea}"]').click()
        expect(p.locator("#dry-total")).to_contain_text(f"{left} "+("von" if de else "of")+" 3")
    select_trial(p,"blindtest")
    blind=p.locator("#blindtest")
    blind.scroll_into_view_if_needed()
    for i in range(7):
        expect(blind).to_have_attribute("data-trial",str(i+1))
        blind.locator('[data-choice="yes"]').click()
        if blind.locator('[data-action="original"]').is_visible():
            blind.locator('[data-action="original"]').click()
            expect(blind.locator("path")).to_have_attribute("d","")
        if i<6:
            blind.locator('[data-action="next"]').click()
    expect(blind.locator("[data-blind-result] b")).to_contain_text("/7")
    blind.locator('[data-action="restart"]').click()
    expect(blind).to_have_attribute("data-trial","1")
    check_visual(p, w, de)
    findings = ranked_rows("finding")
    focus = p.locator("#focus-findings")
    assert focus.evaluate("a=>new URL(a.href).searchParams.get('punkt')")=="finding:"+findings[0]["id"]
    focus.click()
    expect(p.locator("#shown")).to_have_text(str(len(findings)))
    check_catalogue(p,["finding:"+r["id"] for r in findings])
    for i, finding in enumerate(findings):
        if i:
            p.locator("#next").click()
        key = "finding:"+finding["id"]
        check_priority(p,key)
        pin = p.locator(".atlas-pin.has-finding[aria-pressed=true]")
        expect(pin).to_have_attribute("data-key", key)
        expect(pin).to_have_attribute("data-grade", ratings[key]["grade"])
        hue = colors[ratings[key]["grade"]]
        assert pin.evaluate("el=>el.style.getPropertyValue('--dot')")==hue
        assert pin.evaluate("el=>getComputedStyle(el,'::before').backgroundColor")==f"rgb{tuple(bytes.fromhex(hue[1:]))}"
        assert p.locator("#research-panel a").first.get_attribute("href").endswith("/"+finding["source"])
        if finding["id"] == "V161-235-pyramid":
            check_highland_pairs(p.locator("#research-panel"),["235-Right-refine0"])
        if finding["id"] == "V161-237-pyramid":
            check_highland_pairs(p.locator("#research-panel"),["237-Right-standard0","237-Right-refine0"])
        if finding["id"] in {"A27-direction-B3", "LADA-7-dark"} and finding["source"].endswith("legacy-3361b4008074b2fa.json"):
            photo = p.locator('#research-panel img[src$="field-comparison.svg"]')
            photo.evaluate("el=>el.decode()")
            assert photo.evaluate("el=>el.naturalWidth") == 1000
        scores = p.locator("#research-panel .stats strong").all_text_contents()
        assert ("—" in scores) == (finding["opposite"] is None)
        assert p.evaluate("document.documentElement.scrollWidth")<=w
    key = "pyramid:V187-296"
    p.locator("#open-filters").click()
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_transect(p, p.locator("#research-panel"), "V187-296")
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    for batch, proof in (("B079-000","refine"), ("B079-008","refine"),
                         ("B079-016","refine"), ("B079-016","strip"),
                         ("B079-024","refine"), ("B219-160","refine"), ("B233-136","refine"),
                         ("B187-296","refine"), ("B151-320","refine"), ("B194-104","refine")):
        p.locator("#open-filters").click()
        refinement = read(Path(f"research/survey/{batch}-{proof}.json"))
        if proof == "strip":
            refinement = refinement["tiedRefinement"]
        key = "pyramid:"+refinement["id"]
        p.locator("#atlas-search").fill(key)
        p.locator(f'.atlas-result[data-key="{key}"] button').click()
        best = refinement["best"]
        u, v = refinement["origin"]
        panel = p.locator("#research-panel")
        if batch == "B194-104":
            check_model_coast(p, panel)
            panel = panel.locator(".coast-template")
        if batch == "B151-320":
            check_equator(p, panel)
            panel = panel.locator(".equator-template")
        if batch == "B187-296":
            panel = panel.locator(".relief-template")
        expect(panel.locator(".stereo-window img")).to_have_attribute("src", refinement["image"])
        expect(panel.locator(f'a[href$="/survey/{batch}-{proof}.json"]')).to_have_count(1)
        offsets = (0, 300) if batch in ("B233-136","B187-296","B151-320") else (0,)
        check_samples(panel, [(best["x"]-u+dx, best["y"]-v) for dx in offsets], best["side_px"], best["deg"])
        assert p.evaluate("document.documentElement.scrollWidth") <= w
    for code in ("56ebe929", "cc62f438"):
        p.locator("#open-filters").click()
        key = "visual:"+code
        p.locator("#atlas-search").fill(key)
        p.locator(f'.atlas-result[data-key="{key}"] button').click()
        check_chain_153(p.locator("#research-panel"), code)
        assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    for key, asset, tag, count in (("pyramid:V151-240", "B151-240-A4.svg", None, 0),
                                   ("pyramid:V151-242", "V151-242-Right-peak.svg", "rect", 2),
                                   ("visual:2f8894e9", "2f8894e9-eb38a0bf35b6cd13.svg", "circle", 4)):
        p.locator("#atlas-search").fill(key)
        p.locator(f'.atlas-result[data-key="{key}"] button').click()
        panel = p.locator("#research-panel")
        pair = panel.locator(f'a[href$="/{asset}"]')
        pair.locator("img").evaluate("img=>img.decode()")
        if tag:
            toggle = panel.locator(".radar-tools button").first
            toggle.click()
            expect(pair.locator("svg")).to_be_visible()
            expect(pair.locator(tag)).to_have_count(count)
            if tag == "circle":
                expect(pair.locator("path")).to_have_count(8)
                expect(panel.locator('a[href$="/survey/B151-240-fork.json"]')).to_have_count(1)
            toggle.click()
            expect(pair.locator("svg")).to_be_hidden()
        assert p.evaluate("document.documentElement.scrollWidth") <= w
        p.locator("#open-filters").click()
    key = "pyramid:V151-244"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_ridge_151(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V298-021"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_polar_298(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V153-020"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_highland_153(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V052-019"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_north_profile(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V166-287"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_dry_profile(p, p.locator("#research-panel"))
    check_dry_template(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V137-041"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    panel = p.locator("#research-panel .control-template")
    image = panel.locator("img")
    expect(image).to_have_attribute("src", "media/radar/B137-040-041.svg")
    assert image.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [600,300]
    switch = panel.locator(".radar-tools button")
    layer = panel.locator(".stereo-window svg")
    expect(layer).to_be_hidden()
    switch.click()
    expect(layer).to_be_visible()
    pose = read(Path("research/survey/B137-040-refine.json"))["strongest"]["selected"]
    x, y, d, a = pose[:4]
    x, y = x-370+.5, y-241+.5
    check_rectangles(layer, [(x,y,d,d,a), (300+5*(x-120),5*(y-121),5*d,5*d,a)])
    switch.click()
    expect(layer).to_be_hidden()
    expect(panel.locator('a[href$="/survey/B137-040-scale.json"]')).to_have_count(1)
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    key = "pyramid:V180-052"
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    check_control_template(p, p.locator("#research-panel"))
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    side = read(Path("research/survey/B187-296-rotation.json"))
    p.locator("#open-filters").click()
    key = "pyramid:"+side["window"]
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    panel = p.locator("#research-panel .relief-side")
    expect(panel.locator("img")).to_have_attribute("src",side["image"])
    x,y,d,a = side["pose"]
    u,v = side["origin"]
    check_samples(panel,[(x-u,y-v),(x-u+300,y-v)],d,a)
    core = read(Path("research/survey/B187-296-cross.json"))
    best = core["target"]["grid"]["best"]
    p.locator("#open-filters").click()
    key = "pyramid:"+best["window"]
    p.locator("#atlas-search").fill(key)
    p.locator(f'.atlas-result[data-key="{key}"] button').click()
    panel = p.locator("#research-panel")
    proof = panel.locator("a[href$='B187-296-core.svg']")
    expect(proof.locator("img")).to_have_attribute("src",best["image"])
    expect(panel.locator('a[href$="/survey/B187-296-cross.json"]')).to_have_count(1)
    layer = proof.locator("svg")
    button = panel.get_by_role("button",name="Messkreise anzeigen" if de else "Show measuring circles")
    expect(layer).to_be_hidden()
    button.click()
    expect(layer).to_be_visible()
    expect(button).to_have_attribute("aria-pressed","true")
    x,y = (best[k]-o+.5 for k,o in zip(("x","y"),best["origin"]))
    circles = layer.locator("circle")
    assert circles.evaluate_all("""els => els.map(el =>
        ["cx","cy","r"].map(k=>Number(el.getAttribute(k))))""") == [
            [cx,y,r] for cx in (x,x+300) for r in [core["primaryRadius"],*core["ring"]]]
    button.click()
    expect(layer).to_be_hidden()
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    for key, name, size in (("pyramid:V079-015", "angles", [768,384]),
                            ("pyramid:V079-011", "second-a191abac", [600,300])):
        p.locator("#open-filters").click()
        p.locator("#atlas-search").fill(key)
        p.locator(f'.atlas-result[data-key="{key}"] button').click()
        image = p.locator(f'#research-panel img[src="media/radar/B079-008-{name}.svg"]')
        assert image.evaluate("async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]}") == size
        assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    p.locator("#atlas-search").fill("pyramid:V078-242")
    p.locator('.atlas-result[data-key="pyramid:V078-242"] button').click()
    refinement = read(Path("research/survey/B078-240-refine.json"))
    best = refinement["best"]
    u, v = refinement["origin"]
    panel = p.locator("#research-panel")
    expect(panel.locator(".stereo-window img")).to_have_attribute("src", refinement["image"])
    expect(panel.locator('a[href$="/survey/B078-240-refine.json"]')).to_have_count(1)
    check_samples(panel, [(best["x"]-u+dx, best["y"]-v) for dx in (0, 300)], best["side_px"], best["deg"])
    assert p.evaluate("document.documentElement.scrollWidth") <= w
    p.locator("#open-filters").click()
    p.locator("#atlas-search").fill("pyramid:V078-237")
    p.locator('.atlas-result[data-key="pyramid:V078-237"] button').click()
    field = p.locator('#research-panel img[src="media/radar/B078-232-237.svg"]')
    assert field.evaluate("async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]}") == [600, 300]
    expect(p.locator("#research-panel")).to_contain_text("84°")
    expect(p.locator("#research-panel")).to_contain_text("66°")
    p.locator("#open-filters").click()
    p.locator("#atlas-search").fill("pyramid:T13")
    expect(p.locator("#atlas-count")).to_have_text("1 / 1")
    p.locator('.atlas-result[data-key="pyramid:T13"] button').click()
    selection=p.locator("#selection")
    expect(selection).to_have_attribute("data-key","pyramid:T13")
    select_trial(p,"gegenblick")
    p.locator('[data-pyramid="V161-232"]').click()
    expect(selection).to_have_attribute("data-key","pyramid:V161-232")
    check_highland_pairs(p.locator("#research-panel"),["232-Right-joint"])
    field = p.locator('#research-panel img[src$="/B161-232-B1.svg"]')
    assert field.evaluate("async i=>{await i.decode();return [i.naturalWidth,i.naturalHeight]}") == [768,384]
    expect(p.locator("#research-panel a[href$='/survey/B161-232-transfer.json']")).to_have_count(1)
    expect(p.locator('button[data-pose="joint"]')).to_have_attribute("aria-pressed","true")
    select_trial(p,"gegenblick")
    p.locator('[data-pyramid="A10"]').click()
    expect(selection).to_have_attribute("data-key","pyramid:A10")
    single=p.locator('button[data-pose="single"]')
    joint=p.locator('button[data-pose="joint"]')
    expect(joint).to_have_attribute("aria-pressed","true")
    position=p.locator("#record-position")
    centre=position.inner_text()
    single.click()
    expect(position).not_to_have_text(centre)
    joint.click()
    expect(position).to_have_text(centre)
    p.locator("#show-survey").click()
    p.locator("#survey-size").select_option("12")
    large = next(row for row in scan_footprints()["sizes"] if row["side"] == 12)
    for selector, key in [("#survey-all", "areaKm2"), ("#survey-double", "pairedAreaKm2")]:
        expected = f"{large[key]:,}"
        expect(p.locator(selector)).to_contain_text(expected.replace(",", ".") if de else expected)
    p.locator("#water-depth").fill("350")
    p.locator("#flat-view").click()
    p.locator("#share-view").click()
    link=p.locator("#share-status input").input_value()
    assert "view=1" in link and "pose=joint" in link and "extent=12" in link
    p.locator("#water-depth").fill("500")
    expect(p.locator("#share-status")).to_be_hidden()
    assert p.goto(link).ok
    expect(joint).to_have_attribute("aria-pressed","true",timeout=20000)
    expect(position).to_have_text(centre)
    expect(p.locator("#survey-size")).to_have_value("12")
    expect(p.locator("#water-depth")).to_have_value("350")
    expect(p.locator("#flat-view")).to_have_attribute("aria-pressed","true")
    expect(p.locator("#shown")).to_have_text(str(len(context["pyramid"])))
    language=p.locator(".mast .lang")
    language.focus()
    translated=language.get_attribute("href")
    assert translated.endswith("#radar") and "pose=joint" in translated and "pegel=350" in translated
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    print("Giza, blind trial, sensitivity, survey, shared pair",w,"de" if de else "en")


def check_book(p,w,lang,home):
    de=lang=="index"
    assert p.goto(home).ok
    assert p.locator("html").get_attribute("lang")==("de" if de else "en")
    expect(p.locator('.mast a[href="#aufbruch"]')).to_have_count(1)
    vera=p.locator(".mast .brand + .vera-project")
    expect(vera).to_be_visible()
    expect(vera).to_have_accessible_name("a Vera Project")
    expect(vera).to_have_attribute("href",f"https://alexanderr1991.github.io/Vera/{'de' if de else 'en'}/")
    # The start page now has three elements below the interactive globe.
    assert p.locator("#story > *").evaluate_all("els=>els.map(el=>el.id || el.className)")==[
        "hypothese","memoir","giza-entry"]
    expect(p.locator("#wasser + #story")).to_be_visible()
    expect(p.locator("#notebook")).to_be_hidden()
    card=p.locator("#giza-entry")
    dest="https://alexanderr1991.github.io/GIZA/" + ("" if de else "en.html")
    expect(card).to_have_attribute("href",dest)
    expect(p.locator('#shelves a[href="'+dest+'"]')).to_have_count(1)
    expect(card.locator("h2")).to_have_text("Gizeh erkunden" if de else "Explore Giza")
    expect(p.locator('.mast a[href="'+dest+'"]')).to_be_visible()
    expect(p.locator('.spine a[href="'+dest+'"]')).to_have_count(1)
    climate=p.locator("#hypothese")
    expect(climate.locator("summary").first).to_contain_text("bewohnbar" if de else "habitable")
    expect(p.locator("#meere")).to_be_hidden()
    assert climate.bounding_box()["height"]<=(180 if w>740 else 275)
    chapters=["hypothese","meere","sonne","aufbruch","jelitto","giza-entry",
              "human-computer","silizium","versuche","ausblick","register"]
    assert p.locator(", ".join("#"+c for c in chapters)).evaluate_all("els=>els.map(el=>el.id)")==chapters
    assert p.locator(".spine a").evaluate_all("links=>links.map(a=>a.hash.slice(1))")==[
        "","human-computer","silizium","versuche","register"]
    assert p.evaluate("""[...document.querySelectorAll('a[href^="#"]')].every(a=>document.getElementById(a.hash.slice(1)))""")
    selection=p.locator("#selection")
    expect(selection).to_have_attribute("data-key",first_radar,timeout=20000)
    strip=p.locator("#aufbruch + #jelitto .sky-strip")
    expect(strip).to_have_attribute("href", "https://alexanderr1991.github.io/GIZA/"+("jelitto.html" if de else "jelitto-en.html"))
    expect(strip.locator("img")).to_have_attribute("src","media/hamburg.svg")
    assert strip.locator("img").evaluate("async e=>{await e.decode();return e.naturalWidth===1440}")
    expect(p.locator("sun-model")).to_have_count(0)
    assert 60 < strip.bounding_box()["height"] <= 135
    print("Jelitto strip",w,strip.bounding_box())
    check_opening(p,w,de)
    expect(p.locator("#ocean")).to_be_in_viewport()
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    check_scan_progress(p,w,lang)
    expect(p.locator("#shown")).to_have_text(str(len(default_keys)))
    p.locator("#open-filters").click()
    dialog=p.locator("#filters")
    expect(dialog).to_be_visible()
    assert dialog.evaluate("d=>d.scrollWidth<=d.clientWidth")
    expect(dialog.locator("#atlas-search")).to_be_visible()
    expect(dialog.locator("#grade-filters button")).to_have_count(len(colors))
    p.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    p.locator("#next").click()
    check_priority(p,default_keys[(default_keys.index(first_radar)+1)%len(default_keys)])
    selected=selection.get_attribute("data-key")
    p.locator("#flat-view").click()
    expect(p.locator("#flat-view")).to_have_attribute("aria-pressed","true")
    p.locator(".launch").click()
    expect(p).to_have_url(p.url.split("#")[0]+"#aufbruch")
    expect(p.locator("#zuhause h2")).to_have_text("Ein zweites Zuhause?" if de else "A second home?")
    p.locator('#aufbruch a[href="#projection"]').click()
    expect(p).to_have_url(p.url.split("#")[0]+"#projection")
    expect(p.locator("#globe-view")).to_have_attribute("aria-pressed","true")
    expect(p.locator("#ocean")).to_be_in_viewport()
    expect(selection).to_have_attribute("data-key",selected)
    p.locator(".launch").click()
    if w in (1366,320,1280):
        check_desk(p,w,de)
    enter_notebook(p)
    p.locator('.spine [href="#human-computer"]').click()
    check_readings(p,de)
    tabs=p.locator(".trials-nav a")
    assert tabs.evaluate_all("links=>links.map(a=>a.hash)")==[
        "#gegenblick","#massstab","#pixel","#blindtest","#licht"]
    expect(tabs.first).to_have_attribute("aria-current","true")
    expect(p.locator(".panels > section").first).to_have_attribute("id","gegenblick")
    expect(p.locator("#meere")).to_be_hidden()
    expect(p.locator("#gegenblick")).to_be_visible()
    select_trial(p,"pixel")
    p.locator('[data-side="1500"]').click()
    expect(p.locator("#side")).to_have_value("1500")
    expect(p.locator("#size")).to_contain_text("20 px")

    select_trial(p,"gegenblick")
    comparison=p.locator("tellus-comparison")
    comparison.locator("input").fill("75")
    expect(comparison.locator(".t13-field img")).to_have_count(2)
    assert comparison.locator(".t13-field").evaluate("el=>el.style.getPropertyValue('--split')")=="75%"
    comparison.locator("button").click()
    expect(comparison.locator(".t13-template")).to_be_visible()
    comparison.locator("button").click()
    expect(comparison.locator(".t13-template")).to_be_hidden()

    # Returning via the chapter link should restore the first experiment.
    select_trial(p,"massstab")
    p.locator('.spine a[href="#versuche"]').click()
    expect(tabs.first).to_have_attribute("aria-current","true")
    expect(p.locator("#gegenblick")).to_be_visible()
    p.locator(".launch").click()
    expect(p.locator("#notebook")).to_be_hidden()
    climate.locator("summary").first.click()
    expect(p.locator("#meere")).to_be_visible()
    expect(p.locator("#sonne")).to_be_visible()
    level=p.locator("#sea-level")
    level.scroll_into_view_if_needed()
    expect(level).to_be_enabled(timeout=20000)
    expect(p.locator("#sea-share")).to_contain_text("58,8" if de else "58.8")
    level.fill("11000")
    expect(p.locator("#sea-share")).to_contain_text("100")
    level.fill("390")
    expect(p.locator("#sea-share")).to_contain_text("65,2" if de else "65.2")
    enter_notebook(p)
    p.locator("#find").fill("T13")
    matches=p.locator("#shelves a:visible")
    expect(matches.first).to_contain_text("T13")
    assert all("T13" in title for title in matches.all_inner_texts())
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    print("Venus · atlas, chapters, T13, sea and index",w,lang)
    check_expedition(p,w,de)
    if w in (390,1280):
        assert p.goto(home).ok
        expect(selection).to_have_attribute("data-key",first_radar,timeout=20000)
        p.locator(".mast .lang").click()
        expect(p.locator("html")).to_have_attribute("lang","en" if de else "de")
        expect(selection).to_have_attribute("data-key",first_radar,timeout=20000)
        assert "#" not in p.url
        expect(p.locator("#botschaft .contact-sheet")).to_be_in_viewport(ratio=0.99)
    if w in (390,768):
        p.goto("about:blank")
        assert p.goto(home+"#meere").ok
        expect(p.locator("#meere")).to_be_in_viewport()
        assert climate.evaluate("el=>el.open")
        expect(p.locator("#notebook")).to_be_hidden()
        p.locator('#meere a[href="#sonne"]').click()
        expect(p.locator("#sonne")).to_be_in_viewport()
        # Navigate afresh to exercise the asynchronous loading above a bookmark.
        p.goto("about:blank")
        assert p.goto(home+"#blindtest").ok
        expect(selection).to_have_attribute("data-key",first_radar,timeout=20000)
        expect(p.locator("#blindtest img")).to_be_in_viewport()
        expect(p.locator('#blindtest [data-choice="yes"]')).to_be_visible()
        p.locator('#blindtest [data-choice="yes"]').click()
        expect(p.locator("#blindtest [data-blind-result] strong")).to_be_visible()


def check_world(p,w,lang):
    de=lang=="index"
    home=base+("" if de else "en.html")
    check_book(p,w,lang,home)
    assert p.goto(base+("human-computer.html" if de else "human-computer-en.html")).ok
    check_evidence(p,de)
    expect(p.locator(".lang")).to_have_js_property("href",base+("human-computer-en.html" if de else "human-computer.html"))
    expect(p.locator(f'a[href="{lang}.html#human-computer"]').first).to_be_visible()
    plateau=base+("plateau.html" if de else "plateau-en.html")
    assert p.goto(plateau).ok
    model=p.locator("#model")
    expect(model).to_have_attribute("data-scene","gizeh",timeout=20000)
    assert p.evaluate("document.documentElement.scrollWidth")<=w
    assert p.locator("#pins [data-pin^=p]:visible").count()==3
    assert p.locator("#welt a[data-scene]").count()==7
    assert p.locator("#reise article").count()==4
    assert p.locator("#reise .tribute a").first.get_attribute("href")==("jelitto.html" if de else "jelitto-en.html")
    expect(p.locator("#extras")).to_contain_text("0,224" if de else "0.224")
    assert p.locator("header a[href$='#radar']").get_attribute("href")==("index.html" if de else "en.html")+"#radar"
    # Test the actual 3D math against the historical inputs, independently of display copy.
    a,b,c=p.evaluate("""async () => {
      const {forms}=await import('./plateau-data.js')
      const {difference}=await import('./plateau.js')
      return [Math.hypot(forms[1].x,forms[1].z),difference(1),difference(2)]
    }""")
    assert abs(a-486.8775)<.001 and abs(b-.084151)<.00001 and abs(c+39.696026)<.00001
    if w in (1366,390,1280,320):
        def switch(scene):
            p.locator('a[data-scene="'+scene+'"]').click()
            expect(model).to_have_attribute("data-scene",scene)
            assert p.evaluate("document.documentElement.scrollWidth")<=w
        angle=p.locator("#azimuth").get_attribute("style")
        model.press("ArrowRight")
        expect(p.locator("#azimuth")).not_to_have_attribute("style",angle)
        p.locator('#sources [href="#gizeh/spiegel"]').click()
        expect(p.locator("#extras")).to_contain_text("0,297" if de else "0.297")
        switch("nil")
        p.locator("[data-pin=fork]").click()
        expect(p.locator("#sources a").first).to_have_attribute("href","https://www.nature.com/articles/s43247-024-01379-7")
        p.locator("[data-pin=zawyet]").click()
        expect(model).to_have_attribute("data-scene","zawyet")
        p.locator("#extras a").click()
        p.locator("#lid").click()
        expect(p.locator("#lid")).to_have_attribute("aria-pressed","true")
        p.locator("#lid").click()
        expect(p.locator("#lid")).to_have_attribute("aria-pressed","false")
        switch("cheops")
        p.select_option("#station","cheops/king")
        expect(p.locator("#language")).to_have_js_property("href",base+("plateau-en.html" if de else "plateau.html")+"#cheops/king")
        assert p.locator("#sources a").first.get_attribute("href").endswith("cheops.md#kammer")
        switch("form")
        expect(p.locator("#remaining")).to_contain_text("87,5" if de else "87.5")
        p.locator("#cut").fill("0")
        expect(p.locator("#remaining")).to_contain_text("100")
        p.locator("#cut").fill("100")
        expect(p.locator("#remaining")).to_have_text("0 % Volumen übrig" if de else "0% of volume left")
        switch("planeten")
        expect(p.locator("#extras")).to_contain_text("-39,696" if de else "-39.696")
        switch("terra")
        assert p.locator("[data-pin^=r]:visible").count()==3
        p.locator("#north").click()
        p.locator("#expand").click()
        p.keyboard.press("Escape")
        expect(p.locator("#expand")).to_have_attribute("aria-pressed","false")
        switch("gizeh")
        assert p.evaluate("document.documentElement.scrollWidth")<=w
    print("3D ·",w,lang,model.get_attribute("data-renderer"))
    if w in (1366,1280):
        p.goto(home+"#zawyet/vessel",wait_until="commit")
        p.wait_for_url(plateau+"#zawyet/vessel")
        p.locator('#sources a[href^="zawyet/"]').click()
        expect(p.locator(".bottom nav button")).to_have_count(6,timeout=20000)
        expect(p.locator(".bottom")).to_be_visible(timeout=20000)
        assert p.locator("html").get_attribute("lang")==("de" if de else "en")
        assert p.locator("#back").evaluate("a=>a.hash")=="#zawyet/vessel"
        p.locator("#inf").click()
        expect(p.locator("#about")).to_be_visible()
        p.keyboard.press("Escape")
        p.goto(home+"?kreuz=ATLA-2#kreuzungen",wait_until="commit")
        p.wait_for_url(home+"?kreuz=ATLA-2#kreuzungen")
        expect(p.locator("#selection")).to_have_attribute("data-key","pair:ATLA-2")
        p.goto(home+"?bild=BETA-N&spur=1#radar",wait_until="commit")
        p.wait_for_url(home+"?bild=BETA-N&spur=1#radar")
        expect(p.locator("#selection")).to_have_attribute("data-key","radar:BETA-N")
        p.locator("#beta-trace").wait_for()


def check_viewport(size):
    # Each worker owns its Playwright driver, browser and page.
    w, h, lang = size
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        p=browser.new_page(viewport={"width":w,"height":h},reduced_motion="reduce")
        p.set_default_timeout(15000)
        errors=[]
        p.on("pageerror",lambda e: errors.append(str(e)))
        if w in (1366, 320, 1280):
            from check_terrain import verify
            verify(p, base, w, lang == "en")
        check_world(p,w,lang)
        assert not errors,errors
        assert p.goto(base+("search.html" if lang=="en" else "suche.html")).ok
        p.locator("#selection[data-key]").wait_for()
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
        p.locator(".radar-link").click()
        p.locator("#radar-panel").wait_for()
        check_scan_progress(p,w,lang)
        check_filters(p,w)
        assert p.locator("#radar-field").is_hidden()
        choose(p,"radar:PIA00205")
        expect(p.locator("#selection + .jpl-comparison summary")).to_contain_text("PIA00205")
        p.locator("#radar-lines").wait_for()
        assert p.locator("#radar-atlas").get_attribute("href")=="VENUS-01.html#PIA00205"
        assert p.locator("#radar-lines line").count()==len(lines["PIA00205"])
        assert "113°" in p.locator("#radar-reading").inner_text()
        p.select_option("#radar-segment","1")
        assert "114°" in p.locator("#radar-reading").inner_text()
        assert p.locator("#radar-tag").inner_text()=="2"
        p.locator("#radar-lines-toggle").click()
        assert p.locator("#radar-lines").is_hidden()
        p.locator("#radar-lines-toggle").click()
        network = p.locator("#radar-panel .net-toggle")
        network.click()
        expect(p.locator("#radar-plot .net-overlay")).to_be_visible()
        p.locator("#radar-jpl").click()
        expect(p.locator("#radar-plot .net-overlay")).to_have_count(0)
        expect(p.locator("#radar-plot .radar-gyro")).to_have_count(0)
        expect(network).to_be_hidden()
        assert p.locator("#radar-lines").is_hidden() and p.locator("#radar-lines-toggle").is_disabled()
        p.locator("#radar-image").evaluate("e=>e.decode()")
        assert p.locator("#radar-image").get_attribute("src").endswith("PIA00205.jpg")
        p.locator("#radar-fmap").click()
        expect(p.locator("#radar-plot .radar-gyro")).to_have_attribute("data-look","Left")
        expect(p.locator("#radar-plot .net-overlay")).to_be_visible()
        network.click()
        p.locator("#radar-lines").wait_for()
        assert p.locator('.atlas-result[data-key^="radar:"][data-grade=green]').count()==sum(
            ratings["radar:"+r["id"]]["grade"]=="green" for r in radar["sites"])
        choose(p,"radar:BETA-N")
        p.locator("#radar-lines").wait_for()
        assert "120°" in p.locator("#radar-reading").inner_text()
        assert p.locator("#radar-atlas").get_attribute("href")=="VENUS-01.html#BETA-N"
        p.locator("#beta-toggle").click()
        p.locator("#beta-trace").wait_for()
        assert p.locator(".beta-figure").is_visible()
        assert p.locator(".beta-figure").get_attribute("href")=="media/beta-verlauf.png"
        assert "spur=1" in p.url and p.locator("#radar-lines").is_hidden()
        assert p.locator("#beta-trace line.observed").count()==10
        assert p.locator("#beta-trace line.forecast").count()==1
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        p.locator("#beta-nav [data-id=BETA-E]").click()
        p.locator("#beta-trace").wait_for()
        assert p.locator("#selection").get_attribute("data-key")=="radar:BETA-E"
        assert p.locator("#beta-trace line.observed").count()==0
        p.locator("#radar-lines-toggle").click()
        assert p.locator("#beta-trace").is_hidden()
        p.locator("#radar-lines-toggle").click()
        p.locator("#radar-jpl").click()
        assert p.locator("#beta-trace").is_hidden()
        assert p.locator("#radar-image").get_attribute("src").endswith("PIA00205.jpg")
        p.locator("#radar-fmap").click()
        choose(p,"radar:PIA00083")
        assert p.locator("#beta-row").is_hidden()
        p.locator("#radar-field").wait_for()
        assert p.locator("#radar-field").inner_text()=="B3" and p.locator("#radar-lines").is_hidden()
        check_research(p,w)
        choose(p,"radar:PIA00083")
        check_radar_water(p,lang)
        check_crossings(p,w,lang)
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        p.locator(".planet-link").click()
        assert p.url.endswith("#wasser")
        p.locator("#ocean").wait_for()
        p.locator("#radar-panel").wait_for(state="hidden")
        expect(p.locator("#scan-progress")).to_be_visible()
        expect(p.locator("#depth")).to_have_text("340 m")
        p.locator("[data-gel='310']").click()
        assert p.locator("#fraction").inner_text().startswith("58,8" if lang=="index" else "58.8")
        assert p.locator("#level").inner_text()=="+832 m"
        assert p.locator(".place b").all_inner_texts()==["+52 m","+67 m","+57 m"]
        if w==1366:
            for n,wet in [(340,0),(350,2),(360,3)]:
                p.locator("#water-depth").fill(str(n))
                assert p.locator(".place b.below").count()==wet
            p.locator("[data-gel='310']").click()
        p.locator("#flat-view").click()
        assert total_on_map(p)==len(default_keys)+len(water_keys)
        check_priority(p,"water:1")
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        p.locator(".place").nth(1).click()
        p.locator("#globe-view").click()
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
        check_solar(p,w,lang)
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
            p.go_back()
        check_jelitto(p,w,lang)
        check_gallery(p,w,lang)
        assert not errors,errors
        p.close()
        browser.close()


if __name__ == "__main__":
    sizes = [(1366,820,"index"),(390,850,"index"),(320,800,"index"),(1280,790,"en"),(768,900,"en"),(940,810,"index")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        # Consume every result so failed assertions propagate to CI.
        list(pool.map(check_viewport, sizes))
