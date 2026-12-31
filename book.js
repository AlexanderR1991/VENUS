import {shelves} from "./guide.js?v=a10a5dee";

const lang = document.documentElement.lang;
const en = lang === "en";
const get = id => document.getElementById(id);
// The async radar panel can grow by more than a phone screen after the
// browser's initial fragment jump. Keep the requested chapter in place only
// until the reader takes over. Never override history scroll restoration.
function landAtChapter() {
  const target = get(location.hash.slice(1));
  if (!target?.matches(".chapter, #blindtest, #register, #zuhause, #bildquellen, #radar, #sonne, #hypothese, #giza-entry") ||
      performance.getEntriesByType("navigation")[0]?.type === "back_forward") return;
  const controller = new AbortController();
  const observer = new ResizeObserver(() => {
    if (!controller.signal.aborted) target.scrollIntoView({block:"start",behavior:"instant"});
  });
  const stop = () => {
    observer.disconnect();
    controller.abort();
    clearTimeout(deadline);
  };
  const deadline = setTimeout(stop,15000);
  for (const type of ["wheel","touchstart","pointerdown","keydown","hashchange","pagehide"])
    addEventListener(type,stop,{signal:controller.signal,passive:true,capture:true});
  for (const section of document.querySelectorAll("#botschaft, .hydro, .chapter, #blindtest"))
    observer.observe(section);
}
landAtChapter();

const dialog = get("filters");
get("open-filters").onclick = () => {
  dialog.showModal();
  dialog.querySelector("[aria-current]")?.scrollIntoView({block:"nearest"});
  dialog.scrollTop = 0;
  dialog.querySelector(".dialog-head button").focus({preventScroll:true});
};
dialog.onclick = event => {
  if (event.target === dialog && event.clientX > dialog.getBoundingClientRect().right) dialog.close();
};

function syncLanguage() {
  const language = document.querySelector(".lang");
  language.search = location.search;
  language.hash = location.hash;
}
addEventListener("hashchange",syncLanguage);
syncLanguage();

// Give the instrument a stable sky without an animation loop.
const sky = get("stars");
new ResizeObserver(() => {
  const ratio = Math.min(2,devicePixelRatio);
  const w = sky.clientWidth, h = sky.clientHeight;
  sky.width = w*ratio;
  sky.height = h*ratio;
  const c = sky.getContext("2d");
  c.scale(ratio,ratio);
  let seed = 6051;
  const random = () => (seed = seed*16807%2147483647)/2147483647;
  for (let i=0; i<w*h/1850; i++) {
    c.fillStyle = random()>.3 ? "#d4e5ff" : "#ffd3aa";
    c.globalAlpha = .1+random()**3*.62;
    c.beginPath();
    c.arc(random()*w,random()*h,.3+random()**4,0,Math.PI*2);
    c.fill();
  }
}).observe(sky);

const chapters = Array.from(document.querySelectorAll('.spine a[href^="#"]'),link =>
  [link,document.querySelector(link.hash)]);
function track() {
  const current = chapters.filter(([,element]) =>
    element.getBoundingClientRect().top <= innerHeight*.38).at(-1);
  for (const [link] of chapters) {
    if (link === current?.[0]) link.setAttribute("aria-current","location");
    else link.removeAttribute("aria-current");
  }
}
addEventListener("scroll",track,{passive:true});
addEventListener("resize",track);
track();

function resizeSample() {
  const side = get("side").valueAsNumber;
  const pixels = side/75;
  // Ten drawing units per sample. The four faces span two units before scaling.
  get("sample").setAttribute("transform","scale(" + pixels*5 + ")");
  const label = side.toLocaleString(lang)+" m · "+pixels.toLocaleString(lang,{maximumFractionDigits:2})+" px";
  get("size").value = label;
  get("side").setAttribute("aria-valuetext",label);
  for (const button of document.querySelectorAll("[data-side]"))
    button.setAttribute("aria-pressed",String(Number(button.dataset.side)===side));
}
get("side").oninput = resizeSample;
for (const button of document.querySelectorAll("[data-side]")) {
  button.onclick = () => {get("side").value = button.dataset.side; resizeSample()};
}
resizeSample();

// Same topography and volume calculation as the atlas, independent reading position.
async function coast() {
  const {render:paint,model,sites} = await venusTerrain;
  const canvas = get("sea-past"), level = get("sea-level");
  const ctx = canvas.getContext("2d");
  const format = new Intl.NumberFormat(lang,{style:"percent",minimumFractionDigits:1,maximumFractionDigits:1});
  let frame,timer;
  function show(size) {
    const sea = model.flood(level.valueAsNumber);
    const share = sea.wet < 1 && sea.wet >= .9995 ? ">"+format.format(.999) : format.format(sea.wet);
    const value = sea.gel+" m · "+share+(en?" sea":" Meer");
    get("sea-share").value = value;
    level.setAttribute("aria-valuetext",value);
    const dry = sites.map(site => sea.level === null || site.alt >= sea.level);
    const count = dry.filter(Boolean).length;
    get("dry-total").textContent = count + (en ? " of 3 sites dry" : " von 3 Orten trocken");
    get("dry-sites").textContent = dry.map((above,i) =>
      (i+1) + " " + (above ? (en?"land":"Land") : (en?"water":"Meer"))).join("  ·  ");
    for (const button of document.querySelectorAll("[data-sea]"))
      button.setAttribute("aria-pressed",String(Number(button.dataset.sea) === sea.gel));
    const raster = ctx.createImageData(size,size);
    paint(raster.data,size,size,-9,80,sea.level,"globe",195);
    canvas.width = canvas.height = size;
    ctx.putImageData(raster,0,0);
  }
  show(720);
  canvas.hidden = false;
  get("sea-image").hidden = true;
  level.disabled = false;
  for (const button of document.querySelectorAll("[data-sea]")) {
    button.onclick = () => {
      level.value = button.dataset.sea;
      level.dispatchEvent(new Event("input"));
    };
  }
  level.oninput = () => {
    cancelAnimationFrame(frame);
    clearTimeout(timer);
    frame = requestAnimationFrame(() => show(340));
    timer = setTimeout(() => {cancelAnimationFrame(frame);show(720)},150);
  };
}
coast().catch(error => console.warn("Static shoreline",error));

const normalize = text => text.toLowerCase().normalize("NFD").replace(/\p{M}/gu,"").replace(/ß/g,"ss");
const sections = shelves.map(group => {
  const details = document.createElement("details"), title = document.createElement("summary");
  const count = document.createElement("span"), list = document.createElement("div");
  title.append(group[lang],count);
  const items = group.items.map(([deLabel,enLabel,url,enUrl]) => {
    const link = document.createElement("a");
    link.textContent = en ? enLabel : deLabel;
    link.href = en ? enUrl || url : url;
    const home = new URL(en ? "en.html" : "index.html", location.href);
    if (link.origin === home.origin && link.pathname === home.pathname && !link.search && link.hash)
      link.setAttribute("href",link.hash);
    list.append(link);
    return {link, keywords:normalize([group.de,group.en,deLabel,enLabel].join(" "))};
  });
  details.append(title,list);
  get("shelves").append(details);
  return {details,items,count};
});
let searching = false;
function lookup() {
  const words = normalize(get("find").value).trim().split(/\s+/).filter(Boolean);
  let total = 0;
  for (const group of sections) {
    const {details,items,count} = group;
    if (!searching) group.wasOpen = details.open;
    let n = 0;
    for (const {link,keywords} of items) {
      link.hidden = !words.every(word => keywords.includes(word));
      if (!link.hidden) n++;
    }
    details.hidden = !n;
    details.open = words.length ? n>0 : group.wasOpen;
    count.textContent = n;
    total += n;
  }
  searching = words.length>0;
  get("found").value = total+" "+(en ? total===1?"entry":"entries" : total===1?"Eintrag":"Einträge");
  get("empty-index").hidden = total>0;
}
get("find").oninput = lookup;
lookup();

// Corresponding locations, backgrounds and amplitudes for all three variants.
// Face order follows the experiment in benchmark_sidelook (right, bottom, left, top).
async function faces() {
  const response = await fetch("media/radar/sensitivity.json");
  if (!response.ok) throw Error(response.status);
  const report = await response.json();
  const labels = [
    ["v1", en ? "Original" : "Bisher"],
    ["combined", en ? "Extended" : "Erweitert"],
    ["combined_strict", en ? "Extended · strict" : "Erweitert · streng"]
  ];
  const options = get("face-options").querySelectorAll("button");
  const paths = document.querySelectorAll(".face-scene path");
  const source = get("face-source");
  let active = "B";
  source.onchange = () => show(active);
  function show(key) {
    active = key;
    const decoy = key === "two_tone";
    const result = report[source.value][key];
    const shades = decoy ? [1,1,-1,-1] : key === "A" ? [1,-.66,.73,-1] : [1,.73,-.66,-1];
    paths.forEach((face,i) => face.style.fill="hsl(32 16% "+(50+37*shades[i])+"%)");
    for (const option of options) option.setAttribute("aria-pressed",String(option.dataset.face===key));
    const summary = document.createElement("b");
    summary.textContent = decoy ? (en?"Decoys mistaken for targets":"Verwechselte Kontrollquadrate")
                                : (en?"Inserted patterns recovered":"Erkannte Testmuster");
    const rows = labels.map(([method,label]) => {
      const row = document.createElement("div");
      const bar = document.createElement("span");
      bar.style.setProperty("--amount",100*result[method]/result.inserted+"%");
      row.append(label,bar,result[method]+" / "+result.inserted);
      return row;
    });
    const extra = document.createElement("small");
    extra.textContent = (en?"Other detections outside the targets":"Weitere Treffer abseits der Muster") +
      " · " + labels.map(([method])=>result[method+"_unmatched"]).join(" / ");
    get("face-counts").classList.toggle("control",decoy);
    get("face-counts").replaceChildren(summary,...rows,extra);
  }
  for (const button of options) button.onclick = () => show(button.dataset.face);
  show("B");
}
faces().catch(() => {
  get("face-counts").textContent = en ? "Results unavailable. See the experiment log." :
    "Messwerte nicht verfügbar. Alle Zahlen stehen im Versuchsprotokoll.";
});
