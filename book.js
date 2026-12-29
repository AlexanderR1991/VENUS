import {shelves} from "./guide.js";

const lang = document.documentElement.lang;
const en = lang === "en";
const get = id => document.getElementById(id);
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

const chapters = Array.from(document.querySelectorAll(".spine a"),link =>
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
  const {render:paint,model} = await venusTerrain;
  const canvas = get("sea-past"), level = get("sea-level");
  const ctx = canvas.getContext("2d");
  const format = new Intl.NumberFormat(lang,{style:"percent",minimumFractionDigits:1,maximumFractionDigits:1});
  let frame,timer;
  function show(size) {
    const sea = model.flood(level.valueAsNumber);
    const value = sea.gel+" m · "+format.format(sea.wet)+(en?" sea":" Meer");
    get("sea-share").value = value;
    level.setAttribute("aria-valuetext",value);
    const raster = ctx.createImageData(size,size);
    paint(raster.data,size,size,-9,80,sea.level,"globe",195);
    canvas.width = canvas.height = size;
    ctx.putImageData(raster,0,0);
  }
  show(720);
  canvas.hidden = false;
  get("sea-image").hidden = true;
  level.disabled = false;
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
